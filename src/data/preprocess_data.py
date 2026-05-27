"""Preprocess all raw CSV files for the sales analytics project.

What this module does:
- Read all raw CSV files in `data/raw`.
- Standardize missing values.
- Remove duplicates (table-specific key when possible).
- Convert columns to correct data types (int, float, datetime, string).
- Save only one SQLite database: `data/processed/sales_analysis.db`.

Run:
	python -m src.data.preprocess_data
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sqlite3
from typing import Dict, List, Optional

import pandas as pd

# Define configuration for each raw table, including which columns are expected and their types.
@dataclass(frozen=True)
class TableConfig:
	"""Configuration rules for each raw table."""

	name: str
	int_cols: List[str]
	float_cols: List[str]
	currency_cols: List[str]
	date_cols: List[str]
	required_cols: List[str]
	duplicate_subset: Optional[List[str]] = None


TABLE_CONFIGS: Dict[str, TableConfig] = {
	"Product.csv": TableConfig(
		name="Product",
		int_cols=["ProductKey"],
		float_cols=[],
		currency_cols=["Standard Cost"],
		date_cols=[],
		required_cols=["ProductKey", "Product"],
		duplicate_subset=["ProductKey"],
	),
	"Region.csv": TableConfig(
		name="Region",
		int_cols=["SalesTerritoryKey"],
		float_cols=[],
		currency_cols=[],
		date_cols=[],
		required_cols=["SalesTerritoryKey", "Region"],
		duplicate_subset=["SalesTerritoryKey"],
	),
	"Reseller.csv": TableConfig(
		name="Reseller",
		int_cols=["ResellerKey"],
		float_cols=[],
		currency_cols=[],
		date_cols=[],
		required_cols=["ResellerKey", "Reseller"],
		duplicate_subset=["ResellerKey"],
	),
	"Sales.csv": TableConfig(
		name="Sales",
		int_cols=["ProductKey", "ResellerKey", "EmployeeKey", "SalesTerritoryKey", "Quantity"],
		float_cols=[],
		currency_cols=["Unit Price", "Sales", "Cost"],
		date_cols=["OrderDate"],
		required_cols=[
			"SalesOrderNumber",
			"OrderDate",
			"ProductKey",
			"ResellerKey",
			"EmployeeKey",
			"SalesTerritoryKey",
			"Quantity",
			"Unit Price",
			"Sales",
			"Cost",
		],
		duplicate_subset=["SalesOrderNumber", "ProductKey", "ResellerKey"],
	),
	"Salesperson.csv": TableConfig(
		name="Salesperson",
		int_cols=["EmployeeKey", "EmployeeID"],
		float_cols=[],
		currency_cols=[],
		date_cols=[],
		required_cols=["EmployeeKey", "EmployeeID", "Salesperson"],
		duplicate_subset=["EmployeeKey"],
	),
	"SalespersonRegion.csv": TableConfig(
		name="SalespersonRegion",
		int_cols=["EmployeeKey", "SalesTerritoryKey"],
		float_cols=[],
		currency_cols=[],
		date_cols=[],
		required_cols=["EmployeeKey", "SalesTerritoryKey"],
		duplicate_subset=["EmployeeKey", "SalesTerritoryKey"],
	),
	"Targets.csv": TableConfig(
		name="Targets",
		int_cols=["EmployeeID"],
		float_cols=[],
		currency_cols=["Target"],
		date_cols=["TargetMonth"],
		required_cols=["EmployeeID", "Target", "TargetMonth"],
		duplicate_subset=["EmployeeID", "TargetMonth"],
	),
}


def normalize_missing_values(df: pd.DataFrame) -> pd.DataFrame:
	"""Normalize common string markers to pandas missing values."""
	missing_markers = {
		"": pd.NA,
		" ": pd.NA,
		"NA": pd.NA,
		"N/A": pd.NA,
		"na": pd.NA,
		"n/a": pd.NA,
		"NULL": pd.NA,
		"null": pd.NA,
		"None": pd.NA,
		"none": pd.NA,
	}

	for col in df.columns:
		if pd.api.types.is_object_dtype(df[col]):
			df[col] = df[col].astype(str).str.strip().replace(missing_markers)
			df.loc[df[col] == "nan", col] = pd.NA

	return df


def parse_currency(series: pd.Series) -> pd.Series:
	"""Convert currency-like strings such as $500,000 to float."""
	return pd.to_numeric(
		series.astype("string").str.replace("$", "", regex=False).str.replace(",", "", regex=False),
		errors="coerce",
	)


def convert_types(df: pd.DataFrame, config: TableConfig) -> pd.DataFrame:
	"""Convert columns to configured data types if they exist."""
	for col in config.currency_cols:
		if col in df.columns:
			df[col] = parse_currency(df[col])

	for col in config.float_cols:
		if col in df.columns:
			df[col] = pd.to_numeric(df[col], errors="coerce")

	for col in config.date_cols:
		if col in df.columns:
			df[col] = pd.to_datetime(df[col], errors="coerce")

	for col in config.int_cols:
		if col in df.columns:
			df[col] = pd.to_numeric(df[col], errors="coerce")

	return df


def handle_missing_values(df: pd.DataFrame, config: TableConfig) -> pd.DataFrame:
	"""Apply table-safe missing value handling strategy."""
	existing_required = [c for c in config.required_cols if c in df.columns]
	if existing_required:
		df = df.dropna(subset=existing_required)

	for col in df.columns:
		if col in config.int_cols:
			# IDs and counts should be integer after cleaning; nullable int keeps NA-safe behavior.
			df[col] = pd.to_numeric(df[col], errors="coerce")
			if df[col].notna().any():
				df[col] = df[col].round().astype("Int64")
		elif col in config.float_cols or col in config.currency_cols:
			if df[col].notna().any():
				df[col] = df[col].fillna(df[col].median())
		elif col in config.date_cols:
			# Keep datetime64[ns] and use NaT if parsing fails; required date rows were dropped above.
			continue
		else:
			if pd.api.types.is_object_dtype(df[col]) or pd.api.types.is_string_dtype(df[col]):
				df[col] = df[col].fillna("Unknown")

	return df


def preprocess_file(input_path: Path, config: TableConfig) -> tuple[pd.DataFrame, Dict[str, int]]:
	"""Preprocess a single raw file and return cleaned DataFrame + stats."""
	# Raw files may use tab delimiter; let pandas infer separator safely.
	df = pd.read_csv(input_path, sep=None, engine="python")
	rows_before = len(df)

	df = normalize_missing_values(df)
	df = convert_types(df, config)

	if config.duplicate_subset:
		df = df.drop_duplicates(subset=[c for c in config.duplicate_subset if c in df.columns])
	else:
		df = df.drop_duplicates()
	rows_after_dedup = len(df)

	df = handle_missing_values(df, config)
	rows_after_clean = len(df)

	stats = {
		"rows_before": rows_before,
		"rows_after_dedup": rows_after_dedup,
		"rows_after_clean": rows_after_clean,
		"duplicates_removed": rows_before - rows_after_dedup,
		"rows_removed_by_missing": rows_after_dedup - rows_after_clean,
	}

	return df, stats


def cleanup_processed_csv_files(processed_dir: Path) -> int:
	"""Remove previously generated CSV files in processed directory."""
	removed_count = 0
	if not processed_dir.exists():
		return removed_count

	for csv_path in processed_dir.glob("*.csv"):
		csv_path.unlink()
		removed_count += 1

	return removed_count


def preprocess_all(raw_dir: Path, processed_dir: Path) -> None:
	"""Run preprocessing for all configured raw files and write SQLite DB only."""
	print("Starting preprocessing...")
	print(f"Raw data directory: {raw_dir}")
	print(f"Processed data directory: {processed_dir}\n")
	processed_dir.mkdir(parents=True, exist_ok=True)

	removed_csv = cleanup_processed_csv_files(processed_dir)
	if removed_csv > 0:
		print(f"[OK] Removed old processed CSV files: {removed_csv}")

	db_path = processed_dir / "sales_analysis.db"
	if db_path.exists():
		db_path.unlink()

	with sqlite3.connect(db_path) as conn:
		for filename, config in TABLE_CONFIGS.items():
			input_path = raw_dir / filename

			if not input_path.exists():
				print(f"[SKIP] {filename}: file not found")
				continue

			df, stats = preprocess_file(input_path, config)
			df.to_sql(config.name, conn, if_exists="replace", index=False)
			print(
				f"[OK] {filename} -> table {config.name}: "
				f"before={stats['rows_before']}, "
				f"after_dedup={stats['rows_after_dedup']}, "
				f"after_clean={stats['rows_after_clean']}, "
				f"dup_removed={stats['duplicates_removed']}, "
				f"missing_removed={stats['rows_removed_by_missing']}"
			)

	print(f"[OK] SQLite DB created: {db_path}")
	print("\nPreprocessing finished.")


def main() -> None:
	"""CLI entry point."""
	project_root = Path(__file__).resolve().parents[2]
	raw_dir = project_root / "data" / "raw"
	processed_dir = project_root / "data" / "processed"
	preprocess_all(raw_dir=raw_dir, processed_dir=processed_dir)


if __name__ == "__main__":
	main()
