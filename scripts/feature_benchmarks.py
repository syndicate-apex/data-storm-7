from __future__ import annotations

from typing import Sequence

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

DEFAULT_CLUSTER_COLUMNS: list[str] = [
    "Distributor_ID",
    "Outlet_Size",
    "Cooler_Count",
    "Outlet_Type",
    "Latitude",
    "Longitude",
    "Coordinates_Missing",
    "Seasonality_Index",
    "Holiday_Count",
]

NON_LEAKY_CLUSTER_COLUMNS: list[str] = [
    "Outlet_Size",
    "Cooler_Count",
    "Outlet_Type",
    "Latitude",
    "Longitude",
    "Coordinates_Missing",
    "Seasonality_Index",
    "Holiday_Count",
]


def _encode_cluster_frame(frame: pd.DataFrame, cluster_columns: Sequence[str]) -> pd.DataFrame:
    cluster_inputs = frame[list(cluster_columns)].copy()
    categorical_columns = cluster_inputs.select_dtypes(include=["object", "string", "category"]).columns.tolist()
    cluster_frame = pd.get_dummies(cluster_inputs, columns=categorical_columns, dummy_na=False)
    cluster_frame = cluster_frame.apply(pd.to_numeric, errors="coerce").fillna(0)
    return cluster_frame


def _attach_inactive_month_share(frame: pd.DataFrame, monthly_frame: pd.DataFrame | None) -> pd.DataFrame:
    enriched = frame.copy()
    if monthly_frame is None or "No_Transaction_Flag" not in monthly_frame.columns:
        enriched["inactive_month_share"] = 0.0
        return enriched

    if "inactive_month_share" in enriched.columns:
        enriched = enriched.drop(columns=["inactive_month_share"])

    inactive_month_share = (
        monthly_frame.groupby("Outlet_ID")["No_Transaction_Flag"]
        .mean()
        .reset_index(name="inactive_month_share")
    )
    enriched = enriched.merge(inactive_month_share, on="Outlet_ID", how="left")
    enriched["inactive_month_share"] = enriched["inactive_month_share"].fillna(0.0)
    return enriched


def _constraint_uplift(inactive_month_share: pd.Series) -> pd.Series:
    return pd.Series(
        np.select(
            [inactive_month_share >= 0.50, inactive_month_share >= 0.25],
            [0.40, 0.20],
            default=0.00,
        ),
        index=inactive_month_share.index,
    )


def build_structural_cluster_features(
    df_gold: pd.DataFrame,
    monthly_frame: pd.DataFrame | None = None,
    *,
    n_clusters: int = 12,
    random_state: int = 42,
    cluster_columns: Sequence[str] | None = None,
) -> pd.DataFrame:
    """Create a less leaky cluster layer using only static outlet context."""

    cluster_columns = list(cluster_columns or NON_LEAKY_CLUSTER_COLUMNS)
    enriched = _attach_inactive_month_share(df_gold, monthly_frame)
    enriched["historical_capacity_signal"] = (
        0.7 * enriched["max_monthly_sales"]
        + 0.3 * enriched["avg_monthly_sales"]
    )

    cluster_frame = _encode_cluster_frame(enriched, cluster_columns)
    cluster_scaled = StandardScaler().fit_transform(cluster_frame)
    enriched["structural_peer_cluster_id"] = KMeans(
        n_clusters=n_clusters,
        random_state=random_state,
        n_init="auto",
    ).fit_predict(cluster_scaled)

    cluster_stats = (
        enriched.groupby("structural_peer_cluster_id")
        .agg(
            structural_peer_cluster_size=("Outlet_ID", "size"),
            structural_cluster_median_sales=("max_monthly_sales", "median"),
            structural_cluster_top_10_percent_sales=("max_monthly_sales", lambda series: series.quantile(0.9)),
            structural_cluster_max_sales=("max_monthly_sales", "max"),
            structural_cluster_mean_sales=("max_monthly_sales", "mean"),
            structural_cluster_activity_ratio=("activity_ratio", "mean"),
            structural_cluster_constraint_rate=("inactive_month_share", "mean"),
            structural_cluster_capacity_signal=("historical_capacity_signal", "mean"),
        )
        .reset_index()
    )
    cluster_stats["structural_cluster_benchmark_sales"] = (
        0.5 * cluster_stats["structural_cluster_median_sales"]
        + 0.3 * cluster_stats["structural_cluster_top_10_percent_sales"]
        + 0.2 * cluster_stats["structural_cluster_max_sales"]
    )

    enriched = enriched.merge(cluster_stats, on="structural_peer_cluster_id", how="left")
    enriched["structural_constraint_uplift_factor"] = _constraint_uplift(enriched["inactive_month_share"])
    enriched["structural_peer_sales_gap"] = (
        enriched["structural_cluster_benchmark_sales"] - enriched["max_monthly_sales"]
    )
    enriched["structural_peer_sales_ratio"] = (
        enriched["structural_cluster_benchmark_sales"] / enriched["max_monthly_sales"].replace(0, pd.NA)
    )
    enriched["structural_peer_adjusted_demand_score"] = (
        0.30 * enriched["historical_capacity_signal"]
        + 0.40 * enriched["structural_cluster_benchmark_sales"]
        + 0.10 * enriched["structural_constraint_uplift_factor"]
    )
    return enriched


def build_distributor_benchmark_features(
    df_gold: pd.DataFrame,
    monthly_frame: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Create a distributor-level benchmark layer for relative performance comparisons."""

    enriched = _attach_inactive_month_share(df_gold, monthly_frame)
    enriched["historical_capacity_signal"] = (
        0.7 * enriched["max_monthly_sales"]
        + 0.3 * enriched["avg_monthly_sales"]
    )

    distributor_stats = (
        enriched.groupby("Distributor_ID")
        .agg(
            distributor_peer_size=("Outlet_ID", "size"),
            distributor_median_sales=("max_monthly_sales", "median"),
            distributor_top_10_percent_sales=("max_monthly_sales", lambda series: series.quantile(0.9)),
            distributor_max_sales=("max_monthly_sales", "max"),
            distributor_mean_sales=("max_monthly_sales", "mean"),
            distributor_activity_ratio=("activity_ratio", "mean"),
            distributor_constraint_rate=("inactive_month_share", "mean"),
            distributor_capacity_signal=("historical_capacity_signal", "mean"),
        )
        .reset_index()
    )
    distributor_stats["distributor_benchmark_sales"] = (
        0.5 * distributor_stats["distributor_median_sales"]
        + 0.3 * distributor_stats["distributor_top_10_percent_sales"]
        + 0.2 * distributor_stats["distributor_max_sales"]
    )

    enriched = enriched.merge(distributor_stats, on="Distributor_ID", how="left")
    enriched["distributor_constraint_uplift_factor"] = _constraint_uplift(enriched["inactive_month_share"])
    enriched["distributor_sales_gap"] = (
        enriched["distributor_benchmark_sales"] - enriched["max_monthly_sales"]
    )
    enriched["distributor_sales_ratio"] = (
        enriched["distributor_benchmark_sales"] / enriched["max_monthly_sales"].replace(0, pd.NA)
    )
    enriched["distributor_adjusted_demand_score"] = (
        0.30 * enriched["historical_capacity_signal"]
        + 0.40 * enriched["distributor_benchmark_sales"]
        + 0.10 * enriched["distributor_constraint_uplift_factor"]
    )
    return enriched


def build_benchmark_enhanced_gold(
    df_gold: pd.DataFrame,
    monthly_frame: pd.DataFrame | None = None,
    *,
    n_clusters: int = 12,
    random_state: int = 42,
) -> pd.DataFrame:
    """Combine structural peer clustering and distributor benchmark layers."""

    enriched = build_structural_cluster_features(
        df_gold,
        monthly_frame,
        n_clusters=n_clusters,
        random_state=random_state,
    )
    enriched = build_distributor_benchmark_features(enriched, monthly_frame)
    return enriched
