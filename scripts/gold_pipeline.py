from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.feature_benchmarks import build_benchmark_enhanced_gold


BASE_DIR = Path(__file__).resolve().parents[1]
SILVER_DIR = BASE_DIR / "data" / "silver"
GOLD_DIR = BASE_DIR / "data" / "gold"

GOLD_COLUMNS = [
	"Outlet_ID",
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
	"proxy_target",
	"activity_ratio",
	"avg_price_per_liter",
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

MONTHLY_BASE_COLUMNS = [
	"Outlet_ID",
	"Distributor_ID",
	"Seasonality_Index",
	"Holiday_Count",
	"Outlet_Size",
	"Cooler_Count",
	"Outlet_Type",
	"Latitude",
	"Longitude",
	"Coordinates_Missing",
	"max_monthly_sales",
	"avg_monthly_sales",
	"sales_volatility",
	"proxy_target",
	"activity_ratio",
	"avg_price_per_liter",
	"historical_capacity_signal",
]


def _ensure_directory(path: Path) -> None:
	path.mkdir(parents=True, exist_ok=True)


def _first_mode(series: pd.Series) -> object:
	mode = series.dropna().mode()
	if not mode.empty:
		return mode.iloc[0]
	if series.dropna().empty:
		return pd.NA
	return series.dropna().iloc[0]


def _impute_coordinates(frame: pd.DataFrame) -> pd.DataFrame:
	enriched = frame.copy()
	enriched["Latitude"] = pd.to_numeric(enriched["Latitude"], errors="coerce")
	enriched["Longitude"] = pd.to_numeric(enriched["Longitude"], errors="coerce")

	original_missing = (
		((enriched["Latitude"] == 0) & (enriched["Longitude"] == 0))
		| enriched["Latitude"].isna()
		| enriched["Longitude"].isna()
	)
	enriched.loc[original_missing, ["Latitude", "Longitude"]] = np.nan
	enriched["Coordinates_Missing"] = original_missing.astype(int)

	valid = enriched[enriched["Coordinates_Missing"] == 0].copy()
	centroids = valid.groupby("Distributor_ID", dropna=False)[["Latitude", "Longitude"]].mean()
	global_lat = float(valid["Latitude"].mean())
	global_lon = float(valid["Longitude"].mean())

	missing_index = enriched.index[enriched["Coordinates_Missing"] == 1]
	for idx in missing_index:
		outlet_id = str(enriched.at[idx, "Outlet_ID"])
		distributor_id = enriched.at[idx, "Distributor_ID"]
		if distributor_id in centroids.index:
			base_lat = float(centroids.at[distributor_id, "Latitude"])
			base_lon = float(centroids.at[distributor_id, "Longitude"])
		else:
			base_lat = global_lat
			base_lon = global_lon
		digest = hashlib.sha256(outlet_id.encode("utf-8")).hexdigest()
		seed = int(digest[:16], 16)
		rng = np.random.default_rng(seed)
		enriched.at[idx, "Latitude"] = base_lat + float(rng.uniform(-0.01, 0.01))
		enriched.at[idx, "Longitude"] = base_lon + float(rng.uniform(-0.01, 0.01))

	return enriched


def _build_outlet_summary(monthly_frame: pd.DataFrame) -> pd.DataFrame:
	price_frame = monthly_frame.copy()
	price_frame["price_per_liter"] = np.where(
		price_frame["Volume_Liters"] > 0,
		price_frame["Total_Bill_Value"] / price_frame["Volume_Liters"],
		np.nan,
	)

	outlet_summary = (
		monthly_frame.groupby("Outlet_ID", as_index=False)
		.agg(
			Distributor_ID=("Distributor_ID", "first"),
			Outlet_Size=("Outlet_Size", _first_mode),
			Cooler_Count=("Cooler_Count", "first"),
			Outlet_Type=("Outlet_Type", _first_mode),
			Latitude=("Latitude", "first"),
			Longitude=("Longitude", "first"),
			Coordinates_Missing=("Coordinates_Missing", "max"),
			Seasonality_Index=("Seasonality_Index", _first_mode),
			Holiday_Count=("Holiday_Count", lambda series: int(round(series.dropna().mean())) if not series.dropna().empty else 0),
			max_monthly_sales=("Volume_Liters", "max"),
			avg_monthly_sales=("Volume_Liters", "mean"),
			sales_volatility=("Volume_Liters", "std"),
			activity_ratio=("No_Transaction_Flag", lambda series: 1 - series.mean()),
		)
	)

	avg_price = (
		price_frame.loc[price_frame["Volume_Liters"] > 0]
		.groupby("Outlet_ID", as_index=False)["price_per_liter"]
		.mean()
		.rename(columns={"price_per_liter": "avg_price_per_liter"})
	)
	outlet_summary = outlet_summary.merge(avg_price, on="Outlet_ID", how="left")
	outlet_summary["sales_volatility"] = outlet_summary["sales_volatility"].fillna(0)
	outlet_summary["avg_price_per_liter"] = outlet_summary["avg_price_per_liter"].fillna(0)
	outlet_summary["historical_capacity_signal"] = (
		0.7 * outlet_summary["max_monthly_sales"]
		+ 0.3 * outlet_summary["avg_monthly_sales"]
	)
	outlet_summary["proxy_target"] = (
		0.7 * outlet_summary["max_monthly_sales"]
		+ 0.3 * outlet_summary["avg_monthly_sales"]
	)
	return outlet_summary


def build_gold_dataset() -> pd.DataFrame:
	monthly_frame = pd.read_csv(SILVER_DIR / "final_merged_dataset.csv")
	monthly_frame = _impute_coordinates(monthly_frame)

	outlet_summary = _build_outlet_summary(monthly_frame)
	benchmarked_outlets = build_benchmark_enhanced_gold(
		outlet_summary,
		monthly_frame=monthly_frame,
		n_clusters=12,
		random_state=42,
	)

	monthly_base = monthly_frame[["Outlet_ID", "Distributor_ID", "Seasonality_Index", "Holiday_Count"]].merge(
		outlet_summary[
			[
				"Outlet_ID",
				"Outlet_Size",
				"Cooler_Count",
				"Outlet_Type",
				"Latitude",
				"Longitude",
				"Coordinates_Missing",
				"max_monthly_sales",
				"avg_monthly_sales",
				"sales_volatility",
				"proxy_target",
				"activity_ratio",
				"avg_price_per_liter",
				"historical_capacity_signal",
			]
		],
		on="Outlet_ID",
		how="left",
	)

	benchmark_exclusions = set(MONTHLY_BASE_COLUMNS + ["Seasonality_Index", "Holiday_Count"])
	benchmark_columns = [column for column in benchmarked_outlets.columns if column not in benchmark_exclusions]
	benchmark_features = benchmarked_outlets[["Outlet_ID", *benchmark_columns]].copy()

	gold = monthly_base.merge(benchmark_features, on="Outlet_ID", how="left")
	gold = gold.drop(columns=["Year", "Month", "Volume_Liters", "Total_Bill_Value", "No_Transaction_Flag"], errors="ignore")
	gold = gold.drop_duplicates(subset=["Outlet_ID", "Seasonality_Index", "Holiday_Count"]).reset_index(drop=True)
	gold = gold[[column for column in GOLD_COLUMNS if column in gold.columns]]
	return gold


def run_gold_pipeline() -> Path:
	_ensure_directory(GOLD_DIR)
	gold = build_gold_dataset()
	output_path = GOLD_DIR / "gold_final_v1.csv"
	gold.to_csv(output_path, index=False)
	return output_path


def main() -> None:
	output_path = run_gold_pipeline()
	print(f"Wrote gold dataset: {output_path.relative_to(BASE_DIR)}")


if __name__ == "__main__":
	main()