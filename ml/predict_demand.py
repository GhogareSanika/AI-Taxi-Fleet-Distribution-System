"""Demand prediction inference module loading the trained Joblib Random Forest model."""

import json
from functools import lru_cache
from pathlib import Path
from typing import Optional
import joblib

from ml.preprocessing import TIER_LABELS, build_single_feature_row

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODEL_PATH = PROJECT_ROOT / "ml" / "models" / "demand_rf_model.joblib"
DEFAULT_METADATA_PATH = PROJECT_ROOT / "ml" / "models" / "model_metadata.json"

# Simulated mapping from Pune demonstration zones to NCR volume tiers + scenario weights.
# Kept strictly separate from NCR historical evaluation; clearly marked SIMULATED_PUNE_SCENARIO.
PUNE_TO_NCR_TIER_SCENARIO = {
    "PUNE-HIN": {"ncr_tier": "Tier5_Peak", "scenario_multiplier": 1.25, "scenario_note": "Simulated IT Hub rush profile"},
    "PUNE-RLY": {"ncr_tier": "Tier5_Peak", "scenario_multiplier": 1.15, "scenario_note": "Simulated Rail Transit arrival wave"},
    "PUNE-VIM": {"ncr_tier": "Tier4_High", "scenario_multiplier": 1.10, "scenario_note": "Simulated Airport & Commercial zone"},
    "PUNE-HAD": {"ncr_tier": "Tier4_High", "scenario_multiplier": 1.05, "scenario_note": "Simulated East IT Corridor"},
    "PUNE-SHV": {"ncr_tier": "Tier4_High", "scenario_multiplier": 1.00, "scenario_note": "Simulated Central Interchange"},
    "PUNE-BAN": {"ncr_tier": "Tier3_Mid", "scenario_multiplier": 1.05, "scenario_note": "Simulated Tech & Dining corridor"},
    "PUNE-WAK": {"ncr_tier": "Tier3_Mid", "scenario_multiplier": 0.95, "scenario_note": "Simulated Expressway residential zone"},
    "PUNE-KOR": {"ncr_tier": "Tier3_Mid", "scenario_multiplier": 1.00, "scenario_note": "Simulated Hospitality district"},
    "PUNE-KOT": {"ncr_tier": "Tier2_MidLow", "scenario_multiplier": 0.95, "scenario_note": "Simulated Residential & Campus zone"},
    "PUNE-SWA": {"ncr_tier": "Tier2_MidLow", "scenario_multiplier": 0.90, "scenario_note": "Simulated South Bus Terminal zone"},
}


@lru_cache(maxsize=2)
def load_model_and_metadata(
    model_path: str = str(DEFAULT_MODEL_PATH),
    metadata_path: str = str(DEFAULT_METADATA_PATH),
) -> tuple:
    """Load the saved Joblib Random Forest model and JSON metadata."""
    m_path = Path(model_path)
    meta_path = Path(metadata_path)
    if not m_path.exists():
        raise FileNotFoundError(
            f"Trained Random Forest model not found at '{m_path}'. "
            "Run 'python -m ml.train_model' first to train and save the model."
        )
    if not meta_path.exists():
        raise FileNotFoundError(
            f"Model metadata not found at '{meta_path}'. "
            "Run 'python -m ml.train_model' first to generate model metadata."
        )
    model = joblib.load(m_path)
    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    return model, metadata


def clear_model_cache() -> None:
    load_model_and_metadata.cache_clear()


def classify_demand_level(predicted_demand: float, metadata: dict) -> str:
    """Classify predicted demand into HIGH, MEDIUM, or LOW using documented distribution thresholds."""
    thresholds = metadata["demand_thresholds"]
    high_min = float(thresholds["high_min_inclusive"])
    med_min = float(thresholds["medium_min_inclusive"])
    if predicted_demand >= high_min:
        return "HIGH"
    if predicted_demand >= med_min:
        return "MEDIUM"
    return "LOW"


def predict_zone_demand(
    target_date: str,
    target_hour: int,
    zone_code: str,
    zone_name: str,
    event_name: str = "Normal Day",
    model_path: Optional[Path] = None,
    metadata_path: Optional[Path] = None,
) -> dict:
    """Predict demand for a Pune demonstration zone or NCR tier using the trained RF model."""
    m_path = str(model_path or DEFAULT_MODEL_PATH)
    meta_path = str(metadata_path or DEFAULT_METADATA_PATH)
    model, metadata = load_model_and_metadata(m_path, meta_path)

    if zone_code in TIER_LABELS:
        ncr_tier = zone_code
        multiplier = 1.0
        context_type = "HISTORICAL_NCR_MODEL"
        scenario_note = "Direct NCR model tier prediction"
    else:
        scenario = PUNE_TO_NCR_TIER_SCENARIO.get(
            zone_code,
            {"ncr_tier": "Tier3_Mid", "scenario_multiplier": 1.0, "scenario_note": "Simulated default Pune zone scenario"},
        )
        ncr_tier = scenario["ncr_tier"]
        multiplier = float(scenario["scenario_multiplier"])
        context_type = "SIMULATED_PUNE_SCENARIO"
        scenario_note = scenario["scenario_note"]

    features = build_single_feature_row(
        target_date=target_date,
        target_hour=target_hour,
        zone_tier=ncr_tier,
        event_name=event_name,
    )
    raw_ncr_prediction = float(model.predict(features)[0])
    adjusted_demand = round(max(0.0, raw_ncr_prediction * multiplier), 2)
    demand_level = classify_demand_level(adjusted_demand, metadata)

    return {
        "target_date": target_date,
        "target_hour": int(target_hour),
        "zone_code": zone_code,
        "zone_name": zone_name,
        "ncr_model_tier_used": ncr_tier,
        "raw_ncr_model_prediction": round(raw_ncr_prediction, 2),
        "scenario_multiplier": multiplier,
        "predicted_demand": adjusted_demand,
        "demand_level": demand_level,
        "event_type": event_name or "Normal Day",
        "context_type": context_type,
        "scenario_note": scenario_note,
        "model_version": metadata["model_version"],
        "is_validated_on_pune": False,
    }
