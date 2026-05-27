"""Build demand data from raw CSV files and split it into train/test CSV files.

The split is chronological by `Month_Index` so the latest month is used as test.

Run:
	python -m src.data.split_train_test
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def get_project_paths() -> tuple[Path, Path, Path]:
	"""Return project root, raw data directory, and split output directory."""
	project_root = Path(__file__).resolve().parents[2]
	raw_dir = project_root / "data" / "raw"
	splits_dir = project_root / "data" / "splits"
	return project_root, raw_dir, splits_dir


def build_demand_dataset(raw_dir: Path) -> pd.DataFrame:
	"""Create the aggregated demand dataset used by the notebook and training script."""
	sales_df = pd.read_csv(raw_dir / "Sales.csv", sep="\t")
	reseller_df = pd.read_csv(raw_dir / "Reseller.csv", sep="\t")
	product_df = pd.read_csv(raw_dir / "Product.csv", sep="\t")

	sales_df["OrderDate"] = pd.to_datetime(sales_df["OrderDate"], errors="coerce")
	sales_df["Quantity"] = pd.to_numeric(sales_df["Quantity"], errors="coerce")
	sales_df = sales_df.dropna(subset=["OrderDate", "Quantity", "ResellerKey", "ProductKey"])

	df = sales_df.merge(
		reseller_df[["ResellerKey", "State-Province", "City", "Reseller"]],
		on="ResellerKey",
		how="left",
	)
	df = df.merge(product_df[["ProductKey", "Product"]], on="ProductKey", how="left")
	df["YearMonth"] = df["OrderDate"].dt.to_period("M")

	demand_df = (
		df.groupby(["State-Province", "City", "ProductKey", "Product", "YearMonth"], as_index=False)["Quantity"]
		.sum()
	)
	demand_df["Month_Index"] = (demand_df["YearMonth"].dt.year - 2017) * 12 + demand_df["YearMonth"].dt.month
	demand_df = demand_df.sort_values(by=["State-Province", "City", "ProductKey", "Month_Index"]).reset_index(drop=True)
	return demand_df


def split_train_test(demand_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
	"""Split by last month so the newest Month_Index becomes the test set."""
	max_month = demand_df["Month_Index"].max()
	train_df = demand_df[demand_df["Month_Index"] < max_month].copy()
	test_df = demand_df[demand_df["Month_Index"] == max_month].copy()
	return train_df, test_df


def add_lag_features(df: pd.DataFrame) -> pd.DataFrame:
	"""Add lag and rolling features before splitting so test rows retain history."""
	df = df.copy()
	group = df.groupby(["State-Province", "City", "ProductKey"], sort=False)
	df["Lag_1_Month"] = group["Quantity"].shift(1)
	df["Lag_2_Month"] = group["Quantity"].shift(2)
	df["Lag_3_Month"] = group["Quantity"].shift(3)
	df["Lag_12_Month"] = group["Quantity"].shift(12)
	df["Rolling_Mean_3M"] = group["Quantity"].transform(lambda x: x.shift(1).rolling(3, min_periods=1).mean())
	return df.fillna(0).reset_index(drop=True)


def save_splits(train_df: pd.DataFrame, test_df: pd.DataFrame, splits_dir: Path) -> tuple[Path, Path]:
	"""Save split CSV files and return their paths."""
	splits_dir.mkdir(parents=True, exist_ok=True)
	train_path = splits_dir / "train.csv"
	test_path = splits_dir / "test.csv"
	train_df.to_csv(train_path, index=False)
	test_df.to_csv(test_path, index=False)
	return train_path, test_path


def main() -> None:
	"""CLI entry point."""
	_, raw_dir, splits_dir = get_project_paths()
	demand_df = build_demand_dataset(raw_dir)
	demand_df = add_lag_features(demand_df)
	train_df, test_df = split_train_test(demand_df)
	train_path, test_path = save_splits(train_df, test_df, splits_dir)

	print("Đã tạo xong file split:")
	print(f"- Train: {train_path}")
	print(f"- Test : {test_path}")
	print(f"- Train rows: {len(train_df)}")
	print(f"- Test rows : {len(test_df)}")


if __name__ == "__main__":
	main()