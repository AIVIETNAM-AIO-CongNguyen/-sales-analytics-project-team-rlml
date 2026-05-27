import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.analysis.dashboard_analysis import (
    bottom_salespersons_by_sales,
    get_dashboard_filter_options,
    get_salesperson_category_mix,
    get_salesperson_kpis,
    get_salesperson_region_actual_target,
    get_salesperson_yearly_trend,
    top_salespersons_by_sales,
)
from src.analysis.sale_performance import get_kpis, get_kpis_growth


def _render_styles() -> None:
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1rem;
            padding-bottom: 2rem;
            padding-left: 1rem;
            padding-right: 1rem;
        }

        [data-testid="stMetric"] {
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 12px;
            padding: 14px;
            background: rgba(255, 255, 255, 0.03);
        }

        [data-testid="stHorizontalBlock"] {
            gap: 0.75rem;
        }

        .js-plotly-plot .legend {
            position: static !important;
            left: 0 !important;
            top: 0 !important;
            transform: none !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _format_currency(value: float) -> str:
    return f"${value / 1_000_000:.2f}M" if abs(value) >= 1_000_000 else f"${value:,.0f}"


def _sidebar_filters() -> tuple[str, str | None, str | None]:
    options = get_dashboard_filter_options()

    with st.sidebar.expander("👔 Salesperson Analysis", expanded=True):
        view_mode = st.radio(
            "Chọn chế độ xem",
            [
                "📊 Dashboard tổng quan",
                "📈 Actual Sales vs Target Sales by Year",
                "🎯 Target Achievement %",
                "🌍 Actual Sales vs Target Sales by Region",
                "🧩 Actual Sales vs Target by Product Category",
                "🏆 Top 5 Salespersons by Actual Sales",
                "📉 Bottom 5 Salespersons by Actual Sales",
            ],
            label_visibility="collapsed",
        )

    st.sidebar.markdown("---")
    st.sidebar.subheader("🔧 Bộ lọc chung")

    year = st.sidebar.selectbox("Year", ["All"] + options["years"], index=0)
    market = st.sidebar.selectbox("Market", ["All"] + options["markets"], index=0)

    return view_mode, None if year == "All" else year, None if market == "All" else market


def _render_kpis(year_filter: str | None, market_filter: str | None) -> None:
    kpis = get_kpis(year=year_filter, market=market_filter, category=None)
    growth = get_kpis_growth(year=year_filter, market=market_filter, category=None)

    cols = st.columns(5)
    cols[0].metric("Total Revenue", _format_currency(kpis["total_revenue"]), f"{growth['revenue_growth']:.2f}%")
    cols[1].metric("Total Profit", _format_currency(kpis["total_profit"]), f"{growth['profit_growth']:.2f}%")
    cols[2].metric("Total Orders", f"{kpis['total_orders']:,.0f}", f"{growth['orders_growth']:.2f}%")
    cols[3].metric("Profit Margin", f"{kpis['profit_margin']:.2f}%", f"{growth['profit_margin_growth']:.2f}%")
    cols[4].metric("AOV", f"${kpis['aov']:.2f}", f"{growth['aov_growth']:.2f}%")


def _render_table(title: str, df: pd.DataFrame) -> None:
    st.markdown(f"##### {title}")
    st.dataframe(df, use_container_width=True, height=320)


def _combo_trend_figure(df: pd.DataFrame) -> go.Figure | None:
    if df.empty:
        return None

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df["period"],
            y=df["actual_sales"],
            name="Actual Sales",
            marker_color="#22c55e",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["period"],
            y=df["target_sales"],
            name="Target Sales",
            mode="lines+markers",
            line=dict(color="#38bdf8", width=3),
            marker=dict(size=8),
        )
    )
    fig.update_layout(
        height=460,
        xaxis_title="Year",
        yaxis_title="Sales",
        legend=dict(orientation="h", yanchor="bottom", y=1.04, xanchor="left", x=0),
        margin=dict(t=60, b=40),
    )
    return fig


def _gauge_figure(actual_sales: float, target_sales: float, achievement_pct: float) -> go.Figure:
    max_axis = max(150, int(((achievement_pct if achievement_pct else 0) // 25 + 2) * 25))
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number+delta",
            value=achievement_pct,
            number={"suffix": "%", "valueformat": ".1f"},
            delta={"reference": 100, "valueformat": ".1f"},
            domain={"x": [0, 1], "y": [0.03, 0.95]},
            gauge={
                "axis": {"range": [0, max_axis]},
                "bar": {"color": "#22c55e"},
                "steps": [
                    {"range": [0, 80], "color": "rgba(239, 68, 68, 0.25)"},
                    {"range": [80, 100], "color": "rgba(250, 204, 21, 0.25)"},
                    {"range": [100, max_axis], "color": "rgba(34, 197, 94, 0.20)"},
                ],
                "threshold": {"line": {"color": "#f97316", "width": 4}, "thickness": 0.75, "value": 100},
            },
        )
    )
    fig.update_layout(height=300, margin=dict(t=0, b=0, l=20, r=20))
    return fig


def _region_compare_figure(df: pd.DataFrame) -> go.Figure | None:
    if df.empty:
        return None

    fig = go.Figure()
    fig.add_trace(go.Bar(x=df["region"], y=df["actual_sales"], name="Actual Sales", marker_color="#22c55e"))
    fig.add_trace(go.Bar(x=df["region"], y=df["target_sales"], name="Target Sales", marker_color="#38bdf8"))
    fig.update_layout(
        barmode="group",
        height=470,
        xaxis_title="Region",
        yaxis_title="Sales",
        legend=dict(orientation="h", yanchor="bottom", y=1.04, xanchor="left", x=0),
        margin=dict(t=60, b=40),
    )
    return fig


def _category_actual_target_figure(df: pd.DataFrame, total_target: float) -> go.Figure | None:
    """Build grouped bar chart Actual vs Target by product category.

    The function aggregates `actual_sales` by `category` from the provided
    dataframe and allocates the provided `total_target` proportionally to
    categories based on their actual sales share.
    """
    if df.empty:
        return None

    grp = df.groupby("category", as_index=False)["actual_sales"].sum()
    grp = grp.sort_values("actual_sales", ascending=False)
    total_actual = float(grp["actual_sales"].sum() or 0)
    if total_actual and total_target:
        grp["target_sales"] = grp["actual_sales"] / total_actual * float(total_target)
    else:
        grp["target_sales"] = 0.0

    fig = go.Figure()
    fig.add_trace(go.Bar(x=grp["category"], y=grp["actual_sales"], name="Actual Sales", marker_color="#22c55e"))
    fig.add_trace(go.Bar(x=grp["category"], y=grp["target_sales"], name="Target Sales", marker_color="#38bdf8"))
    fig.update_layout(
        barmode="group",
        height=470,
        xaxis_title="Product Category",
        yaxis_title="Sales",
        legend=dict(orientation="h", yanchor="bottom", y=1.04, xanchor="left", x=0),
        margin=dict(t=60, b=40),
    )
    return fig


def _ranking_figure(df: pd.DataFrame, color: str) -> go.Figure | None:
    if df.empty:
        return None

    x_max = float(df["actual_sales"].max() or 0)
    x_padding = x_max * 0.12 if x_max else 1

    fig = go.Figure(
        go.Bar(
            x=df["actual_sales"],
            y=df["salesperson"],
            orientation="h",
            marker_color=color,
            text=df["actual_sales"].apply(_format_currency),
            textposition="inside",
            insidetextanchor="end",
        )
    )
    fig.update_layout(
        height=420,
        xaxis_title="Actual Sales",
        yaxis_title="",
        margin=dict(t=40, b=40),
    )
    fig.update_xaxes(range=[0, x_max + x_padding], automargin=True)
    return fig


def _render_layer_title(title: str, subtitle: str | None = None) -> None:
    st.subheader(title)
    if subtitle:
        st.caption(subtitle)


def _render_overview_dashboard(year_filter: str | None, market_filter: str | None) -> None:
    _render_kpis(year_filter, market_filter)

    st.markdown("---")
    layer1_left, layer1_right = st.columns(2)
    with layer1_left:
        _render_layer_title("Actual Sales vs Target Sales by Year")
        trend_df = get_salesperson_yearly_trend(year=year_filter, market=market_filter)
        trend_fig = _combo_trend_figure(trend_df)
        if trend_fig is None:
            st.info("No data available for the selected filters.")
        else:
            st.plotly_chart(trend_fig, use_container_width=True)
    with layer1_right:
        _render_layer_title("Target Achievement %")
        kpis = get_salesperson_kpis(year=year_filter, market=market_filter)
        gauge_fig = _gauge_figure(kpis["actual_sales"], kpis["target_sales"], kpis["achievement_pct"])
        st.plotly_chart(gauge_fig, use_container_width=True)

    st.markdown("---")
    layer2_left, layer2_right = st.columns(2)
    with layer2_left:
        _render_layer_title("Actual Sales vs Target Sales by Region")
        region_df = get_salesperson_region_actual_target(year=year_filter, market=market_filter)
        region_fig = _region_compare_figure(region_df)
        if region_fig is None:
            st.info("No data available for the selected filters.")
        else:
            st.plotly_chart(region_fig, use_container_width=True)
    with layer2_right:
        _render_layer_title("Actual Sales vs Target by Product Category")
        category_df = get_salesperson_category_mix(year=year_filter, market=market_filter)
        total_target = float(get_salesperson_kpis(year=year_filter, market=market_filter).get("target_sales", 0) or 0)
        category_fig = _category_actual_target_figure(category_df, total_target)
        if category_fig is None:
            st.info("No data available for the selected filters.")
        else:
            st.plotly_chart(category_fig, use_container_width=True)

    st.markdown("---")
    layer3_left, layer3_right = st.columns(2)
    with layer3_left:
        _render_layer_title("Top 5 Salespersons by Actual Sales")
        top_df = top_salespersons_by_sales(year=year_filter, market=market_filter, top_n=5)
        top_fig = _ranking_figure(top_df, "#22c55e")
        if top_fig is None:
            st.info("No data available for the selected filters.")
        else:
            st.plotly_chart(top_fig, use_container_width=True)
    with layer3_right:
        _render_layer_title("Bottom 5 Salespersons by Actual Sales")
        bottom_df = bottom_salespersons_by_sales(year=year_filter, market=market_filter, bottom_n=5)
        bottom_fig = _ranking_figure(bottom_df, "#ef4444")
        if bottom_fig is None:
            st.info("No data available for the selected filters.")
        else:
            st.plotly_chart(bottom_fig, use_container_width=True)


def _render_detail_view(view_mode: str, year_filter: str | None, market_filter: str | None) -> None:
    if view_mode == "📈 Actual Sales vs Target Sales by Year":
        st.subheader("Actual Sales vs Target Sales by Year")
        trend_df = get_salesperson_yearly_trend(year=year_filter, market=market_filter)
        fig = _combo_trend_figure(trend_df)
        if fig is None:
            st.info("No data available for the selected filters.")
            return
        st.plotly_chart(fig, use_container_width=True)
        _render_table("Bảng data - Actual Sales vs Target Sales by Year", trend_df)
        return

    if view_mode == "🎯 Target Achievement %":
        st.subheader("Target Achievement %")
        kpis = get_salesperson_kpis(year=year_filter, market=market_filter)
        fig = _gauge_figure(kpis["actual_sales"], kpis["target_sales"], kpis["achievement_pct"])
        st.plotly_chart(fig, use_container_width=True)
        gauge_df = pd.DataFrame(
            [
                {"metric": "actual_sales", "value": kpis["actual_sales"]},
                {"metric": "target_sales", "value": kpis["target_sales"]},
                {"metric": "achievement_pct", "value": kpis["achievement_pct"]},
                {"metric": "active_salespersons", "value": kpis["active_salespersons"]},
            ]
        )
        _render_table("Bảng data - Target Achievement", gauge_df)
        return

    if view_mode == "🌍 Actual Sales vs Target Sales by Region":
        st.subheader("Actual Sales vs Target Sales by Region")
        region_df = get_salesperson_region_actual_target(year=year_filter, market=market_filter)
        fig = _region_compare_figure(region_df)
        if fig is None:
            st.info("No data available for the selected filters.")
            return
        st.plotly_chart(fig, use_container_width=True)
        _render_table("Bảng data - Actual Sales vs Target Sales by Region", region_df)
        return

    if view_mode == "🧩 Actual Sales vs Target by Product Category":
        st.subheader("Actual Sales vs Target by Product Category")
        category_df = get_salesperson_category_mix(year=year_filter, market=market_filter)
        total_target = float(get_salesperson_kpis(year=year_filter, market=market_filter).get("target_sales", 0) or 0)
        fig = _category_actual_target_figure(category_df, total_target)
        if fig is None:
            st.info("No data available for the selected filters.")
            return
        st.plotly_chart(fig, use_container_width=True)
        _render_table("Bảng data - Actual vs Target by Product Category", category_df.groupby('category', as_index=False)['actual_sales'].sum().rename(columns={'actual_sales':'actual_sales'}))
        return

    if view_mode == "🏆 Top 5 Salespersons by Actual Sales":
        st.subheader("Top 5 Salespersons by Actual Sales")
        top_df = top_salespersons_by_sales(year=year_filter, market=market_filter, top_n=5)
        fig = _ranking_figure(top_df, "#22c55e")
        if fig is None:
            st.info("No data available for the selected filters.")
            return
        st.plotly_chart(fig, use_container_width=True)
        _render_table("Bảng data - Top 5 Salespersons", top_df)
        return

    if view_mode == "📉 Bottom 5 Salespersons by Actual Sales":
        st.subheader("Bottom 5 Salespersons by Actual Sales")
        bottom_df = bottom_salespersons_by_sales(year=year_filter, market=market_filter, bottom_n=5)
        fig = _ranking_figure(bottom_df, "#ef4444")
        if fig is None:
            st.info("No data available for the selected filters.")
            return
        st.plotly_chart(fig, use_container_width=True)
        _render_table("Bảng data - Bottom 5 Salespersons", bottom_df)
        return

    st.info("Chọn một chế độ xem hợp lệ từ sidebar.")


def main() -> None:
    st.set_page_config(page_title="Salesperson Analysis", page_icon="👔", layout="wide")
    _render_styles()

    st.title("Salesperson Analysis")

    view_mode, year_filter, market_filter = _sidebar_filters()

    if view_mode == "📊 Dashboard tổng quan":
        _render_overview_dashboard(year_filter, market_filter)
    else:
        _render_detail_view(view_mode, year_filter, market_filter)


main()
