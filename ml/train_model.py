"""Train and evaluate the Random Forest Regressor on historical NCR 2024 ride demand."""

import json
from datetime import datetime, timezone
from pathlib import Path
import joblib
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

from ml.preprocessing import (
    EVENT_CATEGORIES,
    FEATURE_COLUMNS,
    TIER_LABELS,
    build_zone_hour_demand_dataset,
    load_and_clean_ncr_dataset,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV_PATH = PROJECT_ROOT / "ml" / "data" / "ncr_rides_final_event_dataset_2024.csv"
DEFAULT_MODEL_PATH = PROJECT_ROOT / "ml" / "models" / "demand_rf_model.joblib"
DEFAULT_METADATA_PATH = PROJECT_ROOT / "ml" / "models" / "model_metadata.json"


def train_and_save_model(
    csv_path: Path = DEFAULT_CSV_PATH,
    model_path: Path = DEFAULT_MODEL_PATH,
    metadata_path: Path = DEFAULT_METADATA_PATH,
    n_estimators: int = 30,
    max_depth: int = 8,
    random_state: int = 42,
) -> dict:
    """Train RandomForestRegressor on NCR aggregated zone-hour demand and save artifacts."""
    raw_df = load_and_clean_ncr_dataset(csv_path)
    agg_df, loc_to_tier = build_zone_hour_demand_dataset(raw_df)

    X = agg_df[FEATURE_COLUMNS]
    y = agg_df["demand"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=random_state
    )

    model = RandomForestRegressor(
        n_estimators=n_estimators,
        max_depth=max_depth,
        random_state=random_state,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    mae = float(mean_absolute_error(y_test, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_test, y_pred)))
    r2 = float(r2_score(y_test, y_pred))

    # Distribution-based thresholds derived from actual test-set model predictions
    p40 = float(np.percentile(y_pred, 40))
    p75 = float(np.percentile(y_pred, 75))

    feature_importances = {
        col: round(float(imp), 4)
        for col, imp in zip(FEATURE_COLUMNS, model.feature_importances_)
    }

    model_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.parent.mkdir(parents=True, exist_ok=True)

    joblib.dump(model, model_path)

    metadata = {
        "model_version": f"rf-ncr-v1-{n_estimators}t-d{max_depth}",
        "algorithm": "RandomForestRegressor",
        "hyperparameters": {
            "n_estimators": n_estimators,
            "max_depth": max_depth,
            "random_state": random_state,
        },
        "training_dataset": {
            "source_file": csv_path.name,
            "raw_ride_records": int(len(raw_df)),
            "aggregated_zone_hour_rows": int(len(agg_df)),
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
            "date_min": str(raw_df["Date"].min()),
            "date_max": str(raw_df["Date"].max()),
            "unique_ncr_pickup_locations": int(raw_df["Pickup Location"].nunique()),
        },
        "evaluation_metrics_ncr_test_split": {
            "mae": round(mae, 4),
            "rmse": round(rmse, 4),
            "r2": round(r2, 4),
        },
        "prediction_distribution_ncr_test": {
            "min": round(float(np.min(y_pred)), 4),
            "p25": round(float(np.percentile(y_pred, 25)), 4),
            "p40_medium_threshold": round(p40, 4),
            "median": round(float(np.median(y_pred)), 4),
            "p75_high_threshold": round(p75, 4),
            "max": round(float(np.max(y_pred)), 4),
            "mean": round(float(np.mean(y_pred)), 4),
        },
        "demand_thresholds": {
            "low_max_exclusive": round(p40, 4),
            "medium_min_inclusive": round(p40, 4),
            "high_min_inclusive": round(p75, 4),
            "basis": "40th and 75th percentiles of NCR test-split Random Forest predictions",
        },
        "feature_columns": FEATURE_COLUMNS,
        "feature_importances": feature_importances,
        "tier_labels": TIER_LABELS,
        "event_categories": EVENT_CATEGORIES,
        "ncr_location_tier_counts": {
            tier: sum(1 for v in loc_to_tier.values() if v == tier)
            for tier in TIER_LABELS
        },
        "is_validated_on_pune": False,
        "validation_disclaimer": (
            "Model trained and evaluated exclusively on historical NCR 2024 ride data. "
            "Not validated on actual Pune ride records; Pune forecasts represent simulated "
            "pilot demonstration scenarios."
        ),
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
    }

    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


if __name__ == "__main__":
    summary = train_and_save_model()
    print("Trained Random Forest Demand Model:")
    print(json.dumps(summary["evaluation_metrics_ncr_test_split"], indent=2))
    print("Thresholds:", json.dumps(summary["demand_thresholds"], indent=2))
