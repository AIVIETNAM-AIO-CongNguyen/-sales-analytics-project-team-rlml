from __future__ import annotations

from pathlib import Path

import joblib
import pandas as pd
import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
MODEL_PATH = PROJECT_ROOT / "src" / "model" / "lgbm_demand_model.pkl"


@st.cache_data
def load_data() -> tuple[pd.DataFrame | None, dict, dict, dict, list[str], pd.DataFrame | None]:
	"""Load and aggregate raw CSV data for forecasting."""
	try:
		sales = pd.read_csv(RAW_DIR / "Sales.csv", sep="\t")
		products = pd.read_csv(RAW_DIR / "Product.csv", sep="\t")
		region = pd.read_csv(RAW_DIR / "Region.csv", sep="\t")
		resellers = pd.read_csv(RAW_DIR / "Reseller.csv", sep="\t")

		for col in ["Unit Price", "Sales", "Cost"]:
			sales[col] = (
				sales[col]
				.astype(str)
				.str.replace(r"[$,]", "", regex=True)
				.astype(float)
			)

		sales["Quantity"] = pd.to_numeric(sales["Quantity"], errors="coerce")
		sales["OrderDate"] = pd.to_datetime(sales["OrderDate"], errors="coerce")
		sales = sales.dropna(subset=["OrderDate", "Quantity", "ProductKey", "ResellerKey", "SalesTerritoryKey"])
		sales["YearMonth"] = sales["OrderDate"].dt.to_period("M")
		sales["Unit_Cost"] = sales["Cost"] / sales["Quantity"].replace({0: pd.NA})

		df = (
			sales.merge(region[["SalesTerritoryKey", "Region", "Country"]], on="SalesTerritoryKey", how="left")
			.merge(products[["ProductKey", "Product"]], on="ProductKey", how="left")
			.merge(resellers[["ResellerKey", "Reseller"]], on="ResellerKey", how="left")
		)

		price_dict = df.groupby("ProductKey")["Unit Price"].max().to_dict()
		cost_dict = df.groupby("ProductKey")["Unit_Cost"].max().to_dict()
		pname_dict = df.set_index("ProductKey")["Product"].to_dict()

		demand_df = (
			df.groupby(["Region", "Country", "ProductKey", "YearMonth"], as_index=False)
			.agg(Quantity=("Quantity", "sum"), Sales=("Sales", "sum"), Cost=("Cost", "sum"))
		)
		regions = sorted(df["Region"].dropna().unique().tolist())
		return demand_df, price_dict, cost_dict, pname_dict, regions, df

	except Exception as exc:
		st.error(f"Lỗi khi đọc file CSV: {exc}")
		return None, {}, {}, {}, [], None


@st.cache_resource
def load_model():
	"""Load the trained LightGBM model from src/model."""
	try:
		return joblib.load(MODEL_PATH)
	except Exception as exc:
		st.error(f"Không tải được mô hình: {exc}")
		return None


def _to_month_index(period: pd.Period) -> int:
	return (period.year - 2017) * 12 + period.month


def _prepare_target_data(raw_df: pd.DataFrame, demand_df: pd.DataFrame, selected_region: str, mode: str, selected_reseller: str | None) -> pd.DataFrame:
	"""Return the historical demand rows for the selected forecast scope."""
	if mode == "🌐 1. Dự báo vĩ mô (Toàn bộ Khu vực)":
		return demand_df[demand_df["Region"] == selected_region].copy()

	if not selected_reseller:
		return pd.DataFrame()

	reseller_history = raw_df[raw_df["Reseller"] == selected_reseller].copy()
	if reseller_history.empty:
		return pd.DataFrame()

	return (
		reseller_history.groupby(["ProductKey", "YearMonth"], as_index=False)
		.agg(Quantity=("Quantity", "sum"))
	)


def _forecast_for_target(
	model,
	target_data: pd.DataFrame,
	months_to_predict: int,
	price_dict: dict,
	cost_dict: dict,
	pname_dict: dict,
	selected_region: str,
	country: str,
	target_name: str,
	mode: str,
):
	"""Iteratively forecast quantities, revenue, and cost for each product."""
	if target_data.empty:
		return [], [], [], 0, 0

	target_products = target_data["ProductKey"].dropna().unique()
	forecast_qty: list[dict] = []
	forecast_rev: list[dict] = []
	forecast_cost: list[dict] = []
	total_pred_rev = 0
	total_pred_cost = 0

	base_month = target_data["YearMonth"].max()
	base_idx = _to_month_index(base_month) if pd.notna(base_month) else 0
	progress = st.progress(0, text="Hệ thống AI đang tính toán...")

	for i, p_key in enumerate(target_products):
		progress.progress((i + 1) / len(target_products), text=f"Đang dự báo sản phẩm {i+1}/{len(target_products)}…")

		p_history = target_data[target_data["ProductKey"] == p_key].sort_values("YearMonth")
		qty_hist = p_history["Quantity"].tolist()
		while len(qty_hist) < 12:
			qty_hist.insert(0, 0)
		lags = qty_hist[-12:]

		p_name = pname_dict.get(p_key, f"SP {p_key}")
		price = price_dict.get(p_key, 0)
		cost = cost_dict.get(p_key, 0)

		qty_row = {"Mã SP": p_key, "Tên Sản phẩm": p_name}
		rev_row = {"Mã SP": p_key, "Tên Sản phẩm": p_name}
		cost_row = {"Mã SP": p_key, "Tên Sản phẩm": p_name}

		for month_offset in range(1, months_to_predict + 1):
			lag_1 = lags[-1]
			lag_2 = lags[-2]
			lag_3 = lags[-3]
			lag_12 = lags[-12]
			roll3 = (lag_1 + lag_2 + lag_3) / 3

			inp = pd.DataFrame(
				{
					"State-Province": [country],
					"City": [selected_region],
					"ProductKey": [str(p_key)],
					"Month_Index": [base_idx + month_offset],
					"Lag_1_Month": [lag_1],
					"Lag_2_Month": [lag_2],
					"Lag_3_Month": [lag_3],
					"Lag_12_Month": [lag_12],
					"Rolling_Mean_3M": [roll3],
				}
			)
			for col in ["State-Province", "City", "ProductKey"]:
				inp[col] = inp[col].astype("category")

			pred_qty = max(0, round(float(model.predict(inp)[0])))
			pred_rev = pred_qty * price
			pred_cost = pred_qty * cost

			total_pred_rev += pred_rev
			total_pred_cost += pred_cost

			qty_row[f"T+{month_offset}"] = pred_qty
			rev_row[f"T+{month_offset}"] = f"${pred_rev:,.0f}"
			cost_row[f"T+{month_offset}"] = f"${pred_cost:,.0f}"

			lags.pop(0)
			lags.append(pred_qty)

		forecast_qty.append(qty_row)
		forecast_rev.append(rev_row)
		forecast_cost.append(cost_row)

	progress.empty()
	st.success(f"Đã hoàn tất dự báo cho {target_name}.")
	return forecast_qty, forecast_rev, forecast_cost, total_pred_rev, total_pred_cost


def main() -> None:
	"""Render the forecast dashboard."""
	st.set_page_config(page_title="Hệ thống Dự báo Doanh thu", layout="wide")
	st.title("🔮 Hệ thống Dự báo Nhu cầu & Quản trị Doanh thu")
	st.markdown(
		"Hệ thống phân tích doanh thu 12 tháng qua (thực tế), **đánh giá hiệu suất từng Đại lý**, và dự báo nhu cầu sản phẩm từ **1–6 tháng** tới bằng mô hình AI LightGBM."
	)

	demand_df, price_dict, cost_dict, pname_dict, regions, raw_df = load_data()
	model = load_model()

	if demand_df is None or raw_df is None or model is None:
		st.stop()

	st.sidebar.header("⚙️ Tùy chọn Phân tích")
	selected_region = st.sidebar.selectbox("🌏 Chọn Khu vực (Region)", regions)
	months_to_predict = st.sidebar.slider("📅 Dự báo bao nhiêu tháng tới?", min_value=1, max_value=6, value=3)

	region_data = demand_df[demand_df["Region"] == selected_region].copy()
	if region_data.empty:
		st.warning("Khu vực này chưa có dữ liệu đủ để dự báo.")
		st.stop()

	country_values = region_data["Country"].dropna().unique().tolist()
	country = country_values[0] if country_values else selected_region
	max_month = region_data["YearMonth"].max()
	past_12 = pd.period_range(end=max_month, periods=12, freq="M")
	past_data = region_data[region_data["YearMonth"].isin(past_12)]

	total_past_rev = past_data["Sales"].sum()
	total_past_cost = past_data["Cost"].sum()
	total_past_profit = total_past_rev - total_past_cost
	past_margin = (total_past_profit / total_past_rev * 100) if total_past_rev > 0 else 0

	st.subheader(f"📊 Tổng kết hiệu suất tài chính — {selected_region}, {country}")
	k1, k2, k3, k4 = st.columns(4)
	k1.metric("💰 Doanh thu", f"${total_past_rev:,.0f}")
	k2.metric("📉 Vốn bỏ ra", f"${total_past_cost:,.0f}")
	k3.metric("💵 Lợi nhuận", f"${total_past_profit:,.0f}")
	k4.metric("📊 Biên Lợi nhuận", f"{past_margin:.1f}%")

	st.markdown("---")
	st.subheader(f"🏢 Phân tích & Phân loại Đại lý tại {selected_region}")
	raw_past = raw_df[(raw_df["Region"] == selected_region) & (raw_df["YearMonth"].isin(past_12))]
	good_resellers: list[str] = []

	if not raw_past.empty:
		reseller_stats = (
			raw_past.groupby("Reseller")
			.agg(DoanhThu=("Sales", "sum"), ChiPhi=("Cost", "sum"))
			.reset_index()
		)
		reseller_stats["LoiNhuan"] = reseller_stats["DoanhThu"] - reseller_stats["ChiPhi"]
		reseller_stats["BienLoiNhuan (%)"] = (
			reseller_stats["LoiNhuan"] / reseller_stats["DoanhThu"] * 100
		).fillna(0).round(1)

		def categorize_reseller(row):
			if row["LoiNhuan"] < 0:
				return "🔴 Báo động (Lỗ)"
			if row["BienLoiNhuan (%)"] < 12:
				return "🟡 Kém hiệu quả (Lãi mỏng)"
			if row["DoanhThu"] > reseller_stats["DoanhThu"].quantile(0.80):
				return "⭐ Xuất sắc (Core)"
			return "🟢 Tốt"

		reseller_stats["Trạng thái"] = reseller_stats.apply(categorize_reseller, axis=1)
		reseller_stats = reseller_stats.sort_values("LoiNhuan", ascending=False)
		good_resellers = reseller_stats[reseller_stats["Trạng thái"].isin(["⭐ Xuất sắc (Core)", "🟢 Tốt", "🟡 Kém hiệu quả (Lãi mỏng)"])]["Reseller"].tolist()

		top_reseller = reseller_stats.iloc[0]
		bottom_reseller = reseller_stats.iloc[-1]
		r1, r2 = st.columns(2)
		r1.success(f"🏆 **Đại lý Gánh Team:** {top_reseller['Reseller']} (${top_reseller['LoiNhuan']:,.0f})")
		if bottom_reseller["LoiNhuan"] < 0:
			r2.error(f"⚠️ **Đại lý Báo Động (Lỗ):** {bottom_reseller['Reseller']} (${bottom_reseller['LoiNhuan']:,.0f})")
		else:
			r2.info(f"📉 **Đại lý Lợi nhuận thấp nhất:** {bottom_reseller['Reseller']} (${bottom_reseller['LoiNhuan']:,.0f})")

		with st.expander("🔍 Xem chi tiết toàn bộ Đại lý trong khu vực", expanded=False):
			display_resellers = reseller_stats.copy()
			for col in ["DoanhThu", "ChiPhi", "LoiNhuan"]:
				display_resellers[col] = display_resellers[col].apply(lambda x: f"${x:,.0f}")
			st.dataframe(display_resellers.set_index("Reseller"), use_container_width=True)
	else:
		st.info("Không có dữ liệu mua hàng của các đại lý tại khu vực này.")

	st.markdown("---")
	st.subheader("🔮 Bảng điều khiển AI Dự báo Tương lai")
	forecast_mode = st.radio(
		"Lựa chọn phạm vi dự báo của AI:",
		["🌐 1. Dự báo vĩ mô (Toàn bộ Khu vực)", "🎯 2. Dự báo vi mô (Chọn Đại lý xuất sắc)"],
		horizontal=True,
	)

	selected_target_reseller = None
	if forecast_mode == "🎯 2. Dự báo vi mô (Chọn Đại lý xuất sắc)":
		if good_resellers:
			selected_target_reseller = st.selectbox("Lựa chọn Đại lý để AI dự báo:", good_resellers)
			st.caption("Danh sách này đã được lọc, chỉ bao gồm các đại lý hoạt động có lãi (Trạng thái Xanh/Vàng).")
		else:
			st.warning("Không có đại lý nào đủ điều kiện để dự báo.")

	if st.button("🚀 Chạy Mô hình Dự báo AI", type="primary"):
		target_data = _prepare_target_data(raw_df, demand_df, selected_region, forecast_mode, selected_target_reseller)
		if target_data.empty:
			st.warning("Không có đủ dữ liệu lịch sử để dự báo cho phạm vi đã chọn.")
			st.stop()

		target_name = selected_region if forecast_mode == "🌐 1. Dự báo vĩ mô (Toàn bộ Khu vực)" else selected_target_reseller
		assert target_name is not None
		forecast_qty, forecast_rev, forecast_cost, total_pred_rev, total_pred_cost = _forecast_for_target(
			model,
			target_data,
			months_to_predict,
			price_dict,
			cost_dict,
			pname_dict,
			selected_region,
			country,
			target_name,
			forecast_mode,
		)

		total_pred_profit = total_pred_rev - total_pred_cost
		pred_margin = (total_pred_profit / total_pred_rev * 100) if total_pred_rev > 0 else 0

		st.markdown(f"### 🎯 Chỉ số Tài chính Dự kiến cho: **{target_name}**")
		c1, c2, c3, c4 = st.columns(4)
		c1.metric("💰 Tổng Doanh thu", f"${total_pred_rev:,.0f}")
		c2.metric("📉 Vốn cần chuẩn bị", f"${total_pred_cost:,.0f}")
		c3.metric("💵 Lợi nhuận Thuần", f"${total_pred_profit:,.0f}")
		c4.metric("📊 Biên Lợi nhuận", f"{pred_margin:.1f}%")

		st.markdown("---")
		df_qty = pd.DataFrame(forecast_qty).set_index("Mã SP")
		df_rev = pd.DataFrame(forecast_rev).set_index("Mã SP")
		df_cost = pd.DataFrame(forecast_cost).set_index("Mã SP")

		tab1, tab2, tab3 = st.tabs(["📦 Dự báo Số lượng", "💰 Chi tiết Doanh thu", "📉 Phân bổ Vốn"])
		with tab1:
			st.dataframe(df_qty, use_container_width=True)
		with tab2:
			st.dataframe(df_rev, use_container_width=True)
		with tab3:
			st.dataframe(df_cost, use_container_width=True)


main()