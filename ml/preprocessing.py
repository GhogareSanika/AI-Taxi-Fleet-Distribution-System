"""Data loading, cleaning, zone-tier extraction, and feature engineering for NCR 2024 rides."""

from pathlib import Path
from typing import Tuple
import numpy as np
import pandas as pd

TIER_LABELS = [
    "Tier1_Low",
    "Tier2_MidLow",
    "Tier3_Mid",
    "Tier4_High",
    "Tier5_Peak",
]

FEATURE_COLUMNS = [
    "month",
    "day",
    "hour",
    "day_of_week_num",
    "is_weekend",
    "is_peak_hour",
    "hour_sin",
    "hour_cos",
    "zone_tier_num",
    "event_code",
]

EVENT_CATEGORIES = [
    "Normal Day",
    "Wedding_Season",
    "Monsoon",
    "Navratri",
    "Monsoon_Sales",
    "Diwali",
    "Festive_Sales",
    "Eid-ul-Adha",
    "Eid-ul-Fitr",
    "Christmas",
    "Dussehra",
    "Republic Day",
    "Gandhi Jayanti",
    "New Year",
    "Independence Day",
    "Holi",
]


def load_and_clean_ncr_dataset(csv_path: Path) -> pd.DataFrame:
    """Load the NCR 2024 CSV and clean timestamps, locations, and events."""
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Historical NCR dataset not found at '{csv_path}'. "
            "Cannot train or run demand model without the dataset."
        )

    usecols = [
        "datetime",
        "Date",
        "year",
        "month",
        "day",
        "weekday",
        "hour",
        "Event",
        "Booking Status",
        "Pickup Location",
        "Vehicle Type",
        "Ride Distance",
        "Booking Value",
    ]
    df = pd.read_csv(csv_path, usecols=usecols)
    df["parsed_dt"] = pd.to_datetime(df["datetime"], errors="coerce")
    df = df.dropna(subset=["parsed_dt", "Pickup Location", "Date"]).copy()

    df["Pickup Location"] = df["Pickup Location"].astype(str).str.strip()
    df["Event"] = df["Event"].fillna("Normal Day").astype(str).str.strip()
    df["hour"] = df["hour"].astype(int).clip(0, 23)
    df["month"] = df["month"].astype(int).clip(1, 12)
    df["day"] = df["day"].astype(int).clip(1, 31)
    df["day_of_week_num"] = df["parsed_dt"].dt.dayofweek.astype(int)
    return df


def assign_ncr_zone_tiers(df: pd.DataFrame) -> Tuple[pd.DataFrame, dict[str, str]]:
    """Group the 176 NCR pickup locations into 5 balanced volume tiers."""
    loc_counts = df["Pickup Location"].value_counts()
    tier_series = pd.qcut(
        loc_counts.rank(method="first"),
        q=len(TIER_LABELS),
        labels=TIER_LABELS,
    )
    loc_to_tier = {loc: str(tier) for loc, tier in tier_series.items()}
    enriched = df.copy()
    enriched["zone_tier"] = enriched["Pickup Location"].map(loc_to_tier)
    return enriched, loc_to_tier


def build_zone_hour_demand_dataset(df: pd.DataFrame) -> Tuple[pd.DataFrame, dict[str, str]]:
    """Aggregate NCR rides into zero-filled (Date, hour, zone_tier) demand counts."""
    enriched, loc_to_tier = assign_ncr_zone_tiers(df)

    # Extract observed calendar slots (Date, hour) with their calendar & event attributes
    slot_meta = (
        enriched.groupby(["Date", "month", "day", "day_of_week_num", "hour"], as_index=False)
        .agg(Event=("Event", lambda s: s.mode().iloc[0] if not s.mode().empty else "Normal Day"))
    )

    counts = (
        enriched.groupby(["Date", "hour", "zone_tier"], observed=False)
        .size()
        .reset_index(name="demand")
    )

    tier_frame = pd.DataFrame({"zone_tier": TIER_LABELS})
    grid = slot_meta.merge(tier_frame, how="cross")
    agg = grid.merge(counts, on=["Date", "hour", "zone_tier"], how="left")
    agg["demand"] = agg["demand"].fillna(0).astype(float)

    agg = add_engineered_features(agg)
    return agg, loc_to_tier


def encode_event_name(event_name: str) -> int:
    """Map an event string to a deterministic integer code."""
    cleaned = (event_name or "Normal Day").strip()
    if cleaned in EVENT_CATEGORIES:
        return EVENT_CATEGORIES.index(cleaned)
    return 0


def encode_zone_tier(zone_tier: str) -> int:
    """Map a zone tier label to an ordinal 0..4 index."""
    if zone_tier in TIER_LABELS:
        return TIER_LABELS.index(zone_tier)
    return 2  # Default to Tier3_Mid if unknown


def add_engineered_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add cyclical time, weekend, peak-hour, zone-tier, and event features."""
    out = df.copy()
    out["is_weekend"] = out["day_of_week_num"].isin([5, 6]).astype(int)
    out["is_peak_hour"] = out["hour"].isin([8, 9, 10, 11, 16, 17, 18, 19, 20]).astype(int)
    out["hour_sin"] = np.sin(2.0 * np.pi * out["hour"] / 24.0)
    out["hour_cos"] = np.cos(2.0 * np.pi * out["hour"] / 24.0)
    out["zone_tier_num"] = out["zone_tier"].map(encode_zone_tier).astype(int)
    out["event_code"] = out["Event"].map(encode_event_name).astype(int)
    return out


def build_single_feature_row(
    target_date: str,
    target_hour: int,
    zone_tier: str,
    event_name: str = "Normal Day",
) -> pd.DataFrame:
    """Construct a single-row DataFrame matching FEATURE_COLUMNS for inference."""
    parsed = pd.to_datetime(target_date, errors="raise")
    row = pd.DataFrame(
        [
            {
                "month": int(parsed.month),
                "day": int(parsed.day),
                "hour": int(target_hour),
                "day_of_week_num": int(parsed.dayofweek),
                "zone_tier": zone_tier,
                "Event": event_name or "Normal Day",
            }
        ]
    )
    featured = add_engineered_features(row)
    return featured[FEATURE_COLUMNS]
