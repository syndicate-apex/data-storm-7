from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
BRONZE_DIR = BASE_DIR / "data" / "bronze"
SILVER_DIR = BASE_DIR / "data" / "silver"


def _ensure_directory(path: Path) -> None:
	path.mkdir(parents=True, exist_ok=True)


def _first_mode(series: pd.Series) -> object:
	mode = series.dropna().mode()
	if not mode.empty:
		return mode.iloc[0]
	if series.dropna().empty:
		return pd.NA
	return series.dropna().iloc[0]


def build_outlets() -> pd.DataFrame:
	df_master = pd.read_csv(BRONZE_DIR / "outlet_master.csv")
	df_master = df_master.drop_duplicates().copy()

	for column in df_master.select_dtypes(include=["object", "string"]).columns:
		df_master[column] = df_master[column].astype("string").str.strip()

	df_master["Outlet_Type"] = df_master["Outlet_Type"].replace({"Grocry": "Grocery", "Bakry": "Bakery"})
	df_master["Outlet_Size"] = df_master["Outlet_Size"].replace({"small": "Small"})

	if df_master["Outlet_Size"].isna().any():
		mode_by_cooler = (
			df_master.groupby("Cooler_Count", dropna=False)["Outlet_Size"]
			.agg(_first_mode)
		)
		missing_mask = df_master["Outlet_Size"].isna()
		df_master.loc[missing_mask, "Outlet_Size"] = df_master.loc[missing_mask, "Cooler_Count"].map(mode_by_cooler)

	df_master = df_master[["Outlet_ID", "Outlet_Size", "Cooler_Count", "Outlet_Type"]].sort_values("Outlet_ID").reset_index(drop=True)
	return df_master


def build_coordinates() -> pd.DataFrame:
	df_coor = pd.read_csv(BRONZE_DIR / "outlet_coordinates.csv")
	df_coor = df_coor.drop_duplicates(subset=["Outlet_ID"]).copy()
	df_coor["Latitude"] = pd.to_numeric(df_coor["Latitude"], errors="coerce")
	df_coor["Longitude"] = pd.to_numeric(df_coor["Longitude"], errors="coerce")

	missing_mask = (
		((df_coor["Latitude"] == 0) & (df_coor["Longitude"] == 0))
		| df_coor["Latitude"].isna()
		| df_coor["Longitude"].isna()
	)
	df_coor.loc[missing_mask, ["Latitude", "Longitude"]] = np.nan
	df_coor["Coordinates_Missing"] = missing_mask.astype(int)
	df_coor = df_coor[["Outlet_ID", "Latitude", "Longitude", "Coordinates_Missing"]].sort_values("Outlet_ID").reset_index(drop=True)
	return df_coor


def _complete_panel(df_transactions: pd.DataFrame) -> pd.DataFrame:
	pairs = df_transactions[["Outlet_ID", "Distributor_ID"]].drop_duplicates().reset_index(drop=True)
	years = pd.DataFrame({"Year": sorted(df_transactions["Year"].dropna().astype(int).unique().tolist())})
	months = pd.DataFrame({"Month": list(range(1, 13))})

	full_panel = pairs.merge(years, how="cross").merge(months, how="cross")
	return full_panel


def build_transactions() -> pd.DataFrame:
	df_transactions = pd.read_csv(BRONZE_DIR / "transactions_history_final.csv")
	df_transactions = df_transactions[["Outlet_ID", "Distributor_ID", "Year", "Month", "Volume_Liters", "Total_Bill_Value"]].copy()
	for column in ["Year", "Month"]:
		df_transactions[column] = pd.to_numeric(df_transactions[column], errors="coerce").astype("Int64")
	for column in ["Volume_Liters", "Total_Bill_Value"]:
		df_transactions[column] = pd.to_numeric(df_transactions[column], errors="coerce")

	aggregated = (
		df_transactions.groupby(["Outlet_ID", "Distributor_ID", "Year", "Month"], as_index=False)
		.agg({"Volume_Liters": "sum", "Total_Bill_Value": "sum"})
	)
	complete_panel = _complete_panel(aggregated)
	complete_df = complete_panel.merge(
		aggregated,
		on=["Outlet_ID", "Distributor_ID", "Year", "Month"],
		how="left",
	)
	complete_df["Volume_Liters"] = complete_df["Volume_Liters"].fillna(0)
	complete_df["Total_Bill_Value"] = complete_df["Total_Bill_Value"].fillna(0)
	complete_df["No_Transaction_Flag"] = (complete_df["Volume_Liters"] == 0).astype(int)
	complete_df["Year"] = complete_df["Year"].astype(int)
	complete_df["Month"] = complete_df["Month"].astype(int)
	complete_df = complete_df.sort_values(["Outlet_ID", "Year", "Month"]).reset_index(drop=True)
	return complete_df[["Outlet_ID", "Distributor_ID", "Year", "Month", "Volume_Liters", "Total_Bill_Value", "No_Transaction_Flag"]]


def build_holidays() -> pd.DataFrame:
	df_holidays = pd.read_csv(BRONZE_DIR / "holiday_list.csv")
	df_holidays["Date"] = pd.to_datetime(df_holidays["Date"], errors="coerce")
	df_holidays = df_holidays.dropna(subset=["Date"]).copy()
	df_holidays["Year"] = df_holidays["Date"].dt.year.astype(int)
	df_holidays["Month"] = df_holidays["Date"].dt.month.astype(int)
	holiday_count_df = (
		df_holidays.groupby(["Year", "Month"], as_index=False)
		.size()
		.rename(columns={"size": "Holiday_Count"})
		.sort_values(["Year", "Month"])
		.reset_index(drop=True)
	)
	return holiday_count_df


def build_seasonality() -> pd.DataFrame:
	df = pd.read_csv(BRONZE_DIR / "distributor_seasonality_details.csv")
	df = df[["Distributor_ID", "Year", "Month", "Seasonality_Index"]].copy()
	df["Year"] = pd.to_numeric(df["Year"], errors="coerce").astype(int)
	df["Month"] = pd.to_numeric(df["Month"], errors="coerce").astype(int)
	df["Seasonality_Index"] = df["Seasonality_Index"].astype("string").str.strip()
	df = df.drop_duplicates().sort_values(["Distributor_ID", "Year", "Month"]).reset_index(drop=True)
	return df


def build_holidays_seasonality() -> pd.DataFrame:
	holidays = build_holidays()
	seasonality = build_seasonality()
	merged = seasonality.merge(holidays, on=["Year", "Month"], how="left")
	merged["Holiday_Count"] = merged["Holiday_Count"].fillna(0).astype(int)
	merged = merged[["Distributor_ID", "Year", "Month", "Seasonality_Index", "Holiday_Count"]]
	merged = merged.sort_values(["Distributor_ID", "Year", "Month"]).reset_index(drop=True)
	return merged


def build_outlets_coordinates() -> pd.DataFrame:
	outlets = build_outlets()
	coordinates = build_coordinates()
	merged = outlets.merge(coordinates, on="Outlet_ID", how="left")
	merged = merged[["Outlet_ID", "Outlet_Size", "Cooler_Count", "Outlet_Type", "Latitude", "Longitude", "Coordinates_Missing"]]
	merged = merged.sort_values("Outlet_ID").reset_index(drop=True)
	return merged


def build_outlets_coordinates_transactions() -> pd.DataFrame:
	transactions = build_transactions()
	outlets_coordinates = build_outlets_coordinates()
	merged = transactions.merge(outlets_coordinates, on="Outlet_ID", how="left")
	merged = merged[[
		"Outlet_ID",
		"Distributor_ID",
		"Year",
		"Month",
		"Volume_Liters",
		"Total_Bill_Value",
		"No_Transaction_Flag",
		"Outlet_Size",
		"Cooler_Count",
		"Outlet_Type",
		"Latitude",
		"Longitude",
		"Coordinates_Missing",
	]]
	merged = merged.sort_values(["Outlet_ID", "Year", "Month"]).reset_index(drop=True)
	return merged


def build_final_merged_dataset() -> pd.DataFrame:
	outlets_coordinates_transactions = build_outlets_coordinates_transactions()
	holidays_seasonality = build_holidays_seasonality()
	merged = outlets_coordinates_transactions.merge(
		holidays_seasonality,
		on=["Distributor_ID", "Year", "Month"],
		how="left",
	)
	merged["Holiday_Count"] = merged["Holiday_Count"].fillna(0).astype(int)
	merged = merged[[
		"Outlet_ID",
		"Distributor_ID",
		"Year",
		"Month",
		"Volume_Liters",
		"Total_Bill_Value",
		"No_Transaction_Flag",
		"Outlet_Size",
		"Cooler_Count",
		"Outlet_Type",
		"Latitude",
		"Longitude",
		"Coordinates_Missing",
		"Seasonality_Index",
		"Holiday_Count",
	]]
	merged = merged.sort_values(["Outlet_ID", "Year", "Month"]).reset_index(drop=True)
	return merged


def run_silver_pipeline() -> dict[str, Path]:
	_ensure_directory(SILVER_DIR)

	outlets = build_outlets()
	coordinates = build_coordinates()
	transactions = build_transactions()
	holidays = build_holidays()
	seasonality = build_seasonality()
	holidays_seasonality = build_holidays_seasonality()
	outlets_coordinates = build_outlets_coordinates()
	outlets_coordinates_transactions = build_outlets_coordinates_transactions()
	final_merged = build_final_merged_dataset()

	outputs = {
		"outlets.csv": outlets,
		"coordinates.csv": coordinates,
		"transactions.csv": transactions,
		"holidays.csv": holidays,
		"seasonality.csv": seasonality,
		"holidays-seasonality-cleaned.csv": holidays_seasonality,
		"outlets-coordinates.csv": outlets_coordinates,
		"outlets-coordinates-transactions.csv": outlets_coordinates_transactions,
		"final_merged_dataset.csv": final_merged,
	}

	for file_name, frame in outputs.items():
		frame.to_csv(SILVER_DIR / file_name, index=False)

	return {name: SILVER_DIR / name for name in outputs}


def main() -> None:
	outputs = run_silver_pipeline()
	for name, path in outputs.items():
		print(f"Wrote {name}: {path.relative_to(BASE_DIR)}")


if __name__ == "__main__":
	main()