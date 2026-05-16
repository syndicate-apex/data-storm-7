from __future__ import annotations

from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split


BASE_DIR = Path(__file__).resolve().parents[1]
GOLD_PATH = BASE_DIR / "data" / "gold" / "gold_final_v1.csv"
OUTPUT_DIR = BASE_DIR / "outputs"
TARGET = "proxy_target"
CATEGORICAL_COLUMNS = ["Distributor_ID", "Outlet_Size", "Outlet_Type"]
BASE_FEATURES = [
	"Distributor_ID",
	"Outlet_Size",
	"Cooler_Count",
	"Outlet_Type",
	"Latitude",
	"Longitude",
	"Coordinates_Missing",
	"Seasonality_Index",
	"Holiday_Count",
	"max_monthly_sales",
	"avg_monthly_sales",
	"sales_volatility",
	"activity_ratio",
	"avg_price_per_liter",
]


def _ensure_directory(path: Path) -> None:
	path.mkdir(parents=True, exist_ok=True)


def prepare_features(frame: pd.DataFrame, feature_columns: list[str]) -> pd.DataFrame:
	features = frame[feature_columns].copy()
	for column in feature_columns:
		if column in CATEGORICAL_COLUMNS:
			features[column] = features[column].fillna("Missing").astype("category")
		else:
			features[column] = pd.to_numeric(features[column], errors="coerce")
	return features


def regression_metrics(y_true: pd.Series, y_pred: np.ndarray) -> dict[str, float]:
	return {
		"rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
		"mae": float(mean_absolute_error(y_true, y_pred)),
		"r2": float(r2_score(y_true, y_pred)),
	}


def train_experiment(frame: pd.DataFrame, feature_columns: list[str], experiment_name: str) -> tuple[lgb.LGBMRegressor, pd.DataFrame, pd.DataFrame]:
	X = prepare_features(frame, feature_columns)
	y = frame[TARGET].astype(float)

	X_train, X_val, y_train, y_val = train_test_split(
		X,
		y,
		test_size=0.2,
		random_state=42,
	)

	model = lgb.LGBMRegressor(
		n_estimators=3000,
		learning_rate=0.03,
		num_leaves=31,
		subsample=0.85,
		colsample_bytree=0.85,
		random_state=42,
	)

	model.fit(
		X_train,
		y_train,
		eval_set=[(X_val, y_val)],
		eval_metric="rmse",
		categorical_feature=[column for column in feature_columns if column in CATEGORICAL_COLUMNS],
		callbacks=[lgb.early_stopping(50, verbose=False), lgb.log_evaluation(0)],
	)

	train_pred = model.predict(X_train, num_iteration=model.best_iteration_)
	val_pred = model.predict(X_val, num_iteration=model.best_iteration_)

	metrics = pd.DataFrame(
		[
			{
				"experiment": experiment_name,
				**regression_metrics(y_train, train_pred),
				"split": "train",
			},
			{
				"experiment": experiment_name,
				**regression_metrics(y_val, val_pred),
				"split": "validation",
			},
		]
	)

	importance = pd.DataFrame(
		{
			"feature": feature_columns,
			"importance": model.feature_importances_,
		}
	).sort_values("importance", ascending=False)

	return model, metrics, importance


def build_benchmark_features() -> list[str]:
	safe_features = [
		column
		for column in BASE_FEATURES
		if column not in {
			"max_monthly_sales",
			"avg_monthly_sales",
			"sales_volatility",
			"avg_price_per_liter",
		}
	]

	return safe_features + [
		"historical_capacity_signal",
		"structural_peer_cluster_id",
		"structural_peer_cluster_size",
		"structural_cluster_median_sales",
		"structural_cluster_top_10_percent_sales",
		"structural_cluster_max_sales",
		"structural_cluster_mean_sales",
		"structural_cluster_activity_ratio",
		"structural_cluster_constraint_rate",
		"structural_cluster_capacity_signal",
		"structural_cluster_benchmark_sales",
		"structural_constraint_uplift_factor",
		"structural_peer_sales_gap",
		"structural_peer_sales_ratio",
		"structural_peer_adjusted_demand_score",
		"inactive_month_share",
		"distributor_peer_size",
		"distributor_median_sales",
		"distributor_top_10_percent_sales",
		"distributor_max_sales",
		"distributor_mean_sales",
		"distributor_activity_ratio",
		"distributor_constraint_rate",
		"distributor_capacity_signal",
		"distributor_benchmark_sales",
		"distributor_constraint_uplift_factor",
		"distributor_sales_gap",
		"distributor_sales_ratio",
		"distributor_adjusted_demand_score",
	]


def run_model_pipeline() -> Path:
	_ensure_directory(OUTPUT_DIR)

	benchmark_gold = pd.read_csv(GOLD_PATH)
	benchmark_features = build_benchmark_features()
	benchmark_model, benchmark_metrics, _ = train_experiment(
		benchmark_gold,
		benchmark_features,
		"structural_cluster_distributor_benchmark",
	)

	submission_features = prepare_features(benchmark_gold, benchmark_features)
	submission_scores = benchmark_model.predict(
		submission_features,
		num_iteration=benchmark_model.best_iteration_,
	)

	submission = (
		benchmark_gold.assign(predicted_potential=submission_scores)
		.groupby("Outlet_ID", as_index=False)["predicted_potential"]
		.max()
		.rename(columns={"predicted_potential": "Maximum_Monthly_Liters"})
		.sort_values("Outlet_ID")
	)

	output_path = OUTPUT_DIR / "team_syndicate_predictions.csv"
	submission.to_csv(output_path, index=False)

	print("Model metrics:")
	print(benchmark_metrics.to_string(index=False))
	return output_path


def main() -> None:
	output_path = run_model_pipeline()
	print(f"Wrote submission file: {output_path.relative_to(BASE_DIR)}")


if __name__ == "__main__":
	main()