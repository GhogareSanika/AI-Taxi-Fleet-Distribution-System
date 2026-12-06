"""Phase 2 tests: ML prediction, hotspot detection, and driver allocation engine."""

from pathlib import Path
import pytest

from ml.allocation_engine import generate_allocation_plan, haversine_km
from ml.hotspot_detection import identify_zone_hotspots
from ml.predict_demand import clear_model_cache, predict_zone_demand


def test_real_rf_predictions_vary_by_hour_and_fail_loudly_if_missing(tmp_path: Path):
    peak = predict_zone_demand(
        target_date="2026-12-07",
        target_hour=18,
        zone_code="PUNE-HIN",
        zone_name="Hinjewadi IT Park",
        event_name="Normal Day",
    )
    overnight = predict_zone_demand(
        target_date="2026-12-07",
        target_hour=3,
        zone_code="PUNE-HIN",
        zone_name="Hinjewadi IT Park",
        event_name="Normal Day",
    )
    ncr_direct = predict_zone_demand(
        target_date="2024-08-23",
        target_hour=18,
        zone_code="Tier5_Peak",
        zone_name="NCR Tier 5 Peak",
        event_name="Monsoon",
    )

    assert peak["predicted_demand"] > overnight["predicted_demand"]
    assert peak["demand_level"] == "HIGH"
    assert overnight["demand_level"] == "LOW"
    assert peak["context_type"] == "SIMULATED_PUNE_SCENARIO"
    assert peak["is_validated_on_pune"] is False
    assert ncr_direct["context_type"] == "HISTORICAL_NCR_MODEL"

    clear_model_cache()
    with pytest.raises(FileNotFoundError):
        predict_zone_demand(
            target_date="2026-12-07",
            target_hour=18,
            zone_code="PUNE-HIN",
            zone_name="Hinjewadi IT Park",
            model_path=tmp_path / "missing.joblib",
            metadata_path=tmp_path / "missing.json",
        )
    clear_model_cache()


def test_hotspot_and_allocation_engine_no_double_booking():
    zones = [
        {"id": 1, "code": "PUNE-HIN", "name": "Hinjewadi IT Park", "city": "Pune", "latitude": 18.5913, "longitude": 73.7389},
        {"id": 2, "code": "PUNE-KOT", "name": "Kothrud", "city": "Pune", "latitude": 18.5074, "longitude": 73.8077},
        {"id": 3, "code": "PUNE-SWA", "name": "Swargate", "city": "Pune", "latitude": 18.5018, "longitude": 73.8636},
    ]
    drivers_by_zone = {
        1: {"available_drivers": 0, "busy_drivers": 1, "assigned_drivers": 0},
        2: {"available_drivers": 3, "busy_drivers": 0, "assigned_drivers": 0},
        3: {"available_drivers": 2, "busy_drivers": 0, "assigned_drivers": 0},
    }
    hotspot_result = identify_zone_hotspots(
        target_date="2026-12-07",
        target_hour=18,
        zones=zones,
        drivers_by_zone=drivers_by_zone,
    )
    assert len(hotspot_result["hotspots"]) == 3
    hin = next(h for h in hotspot_result["hotspots"] if h["zone_code"] == "PUNE-HIN")
    assert hin["demand_level"] == "HIGH"
    assert hin["marker_color"] == "red"

    drivers = [
        {"id": 10, "driver_code": "DRV-101", "name": "Driver A", "status": "AVAILABLE", "current_zone_id": 2, "current_zone_name": "Kothrud", "latitude": 18.5074, "longitude": 73.8077},
        {"id": 11, "driver_code": "DRV-102", "name": "Driver B", "status": "AVAILABLE", "current_zone_id": 2, "current_zone_name": "Kothrud", "latitude": 18.5080, "longitude": 73.8090},
        {"id": 12, "driver_code": "DRV-103", "name": "Driver C (Locked)", "status": "AVAILABLE", "current_zone_id": 3, "current_zone_name": "Swargate", "latitude": 18.5018, "longitude": 73.8636},
    ]
    plan = generate_allocation_plan(
        zone_forecasts=hotspot_result["hotspots"],
        drivers=drivers,
        active_allocated_driver_ids=[12],
    )
    recommended_driver_ids = [r["driver_id"] for r in plan["recommendations"]]
    assert 12 not in recommended_driver_ids
    assert len(recommended_driver_ids) == len(set(recommended_driver_ids))
    assert haversine_km(18.5074, 73.8077, 18.5913, 73.7389) > 0
