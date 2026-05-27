"""Train a LightGBM demand forecasting model from pre-split CSV files.

This script expects `data/splits/train.csv` and `data/splits/test.csv`.
If the files do not exist, it will generate them using `src.data.split_train_test`.

Run:
	python -m src.training.train_lgbm
"""

from __future__ import annotations

from pathlib import Path

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error

from src.data.split_train_test import get_project_paths, save_splits, split_train_test


FEATURES = [
	"State-Province",
	"City",
	"ProductKey",
	"Month_Index",
	"Lag_1_Month",
	"Lag_2_Month",
	"Lag_3_Month",
	"Lag_12_Month",
	"Rolling_Mean_3M",
]
TARGET = "Quantity"
CATEGORICAL_FEATURES = ["State-Province", "City", "ProductKey"]


def load_or_create_splits(raw_dir: Path, splits_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
	"""Load split CSVs or create them from raw data when missing."""
	train_path = splits_dir / "train.csv"
	test_path = splits_dir / "test.csv"
	if train_path.exists() and test_path.exists():
		train_df = pd.read_csv(train_path)
		test_df = pd.read_csv(test_path)
		return train_df, test_df

	from src.data.split_train_test import build_demand_dataset, add_lag_features

	demand_df = build_demand_dataset(raw_dir)
	demand_df = add_lag_features(demand_df)
	train_df, test_df = split_train_test(demand_df)
	save_splits(train_df, test_df, splits_dir)
	return train_df, test_df


def prepare_model_frame(df: pd.DataFrame) -> pd.DataFrame:
	"""Apply feature engineering and categorical casting."""
	model_df = df.copy()
	model_df["ProductKey"] = model_df["ProductKey"].astype(str)
	for col in CATEGORICAL_FEATURES:
		model_df[col] = model_df[col].astype("category")
	return model_df


def train_model(train_df: pd.DataFrame, test_df: pd.DataFrame):
	"""Train LightGBM and return fitted model plus evaluation metrics."""
	X_train = train_df[FEATURES]
	y_train = train_df[TARGET]
	X_test = test_df[FEATURES]
	y_test = test_df[TARGET]

	model = lgb.LGBMRegressor(
		n_estimators=1000,
		learning_rate=0.05,
		random_state=42,
		n_jobs=-1,
	)
	model.fit(
		X_train,
		y_train,
		eval_set=[(X_test, y_test)],
		eval_metric="mae",
		categorical_feature=CATEGORICAL_FEATURES,
		callbacks=[lgb.early_stopping(stopping_rounds=50)],
	)

	predictions = model.predict(X_test)
	predictions = np.maximum(0, predictions).round(0)
	mae = mean_absolute_error(y_test, predictions)

	test_scored = test_df.copy()
	test_scored["LGBM_Predicted"] = predictions
	real_sales = test_scored[test_scored[TARGET] > 0]
	real_sales_mae = mean_absolute_error(real_sales[TARGET], real_sales["LGBM_Predicted"]) if not real_sales.empty else float("nan")

	return model, mae, real_sales_mae, test_scored


def save_model(model, model_dir: Path) -> Path:
	"""Save model artifact to src/model."""
	model_dir.mkdir(parents=True, exist_ok=True)
	model_path = model_dir / "lgbm_demand_model.pkl"
	joblib.dump(model, model_path)
	return model_path


def main() -> None:
	"""CLI entry point."""
	project_root, raw_dir, splits_dir = get_project_paths()
	train_raw, test_raw = load_or_create_splits(raw_dir, splits_dir)

	train_df = prepare_model_frame(train_raw)
	test_df = prepare_model_frame(test_raw)

	model, mae, real_sales_mae, test_scored = train_model(train_df, test_df)
	model_path = save_model(model, project_root / "src" / "model")

	print("Đã train xong mô hình LightGBM.")
	print(f"MAE trên test: {mae:.2f}")
	print(f"MAE trên các mặt hàng có phát sinh giao dịch: {real_sales_mae:.2f}")
	print(f"Đã lưu model tại: {model_path}")
	print("\nMẫu so sánh thực tế vs dự đoán:")
	print(test_scored[["State-Province", "City", "Product", TARGET, "LGBM_Predicted"]].head(10))


if __name__ == "__main__":
	main()