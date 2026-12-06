"""Hotspot identification combining ML demand predictions with zone fleet availability."""

from pathlib import Path
from typing import Optional

from ml.predict_demand import load_model_and_metadata, predict_zone_demand


def identify_zone_hotspots(
    target_date: str,
    target_hour: int,
    zones: list[dict],
    drivers_by_zone: dict[int, dict],
    event_name: str = "Normal Day",
    model_path: Optional[Path] = None,
    metadata_path: Optional[Path] = None,
) -> dict:
    """Compute demand predictions and hotspot classifications for all active zones."""
    _, metadata = load_model_and_metadata(
        str(model_path or Path(__file__).resolve().parents[1] / "ml" / "models" / "demand_rf_model.joblib"),
        str(metadata_path or Path(__file__).resolve().parents[1] / "ml" / "models" / "model_metadata.json"),
    )

    hotspots = []
    for zone in zones:
        pred = predict_zone_demand(
            target_date=target_date,
            target_hour=target_hour,
            zone_code=zone["code"],
            zone_name=zone["name"],
            event_name=event_name,
            model_path=model_path,
            metadata_path=metadata_path,
        )
        counts = drivers_by_zone.get(zone["id"], {})
        available = int(counts.get("available_drivers", 0))
        busy = int(counts.get("busy_drivers", 0))
        assigned = int(counts.get("assigned_drivers", 0))

        color_map = {"HIGH": "red", "MEDIUM": "orange", "LOW": "green"}
        hotspots.append(
            {
                "zone_id": zone["id"],
                "zone_code": zone["code"],
                "zone_name": zone["name"],
                "city": zone["city"],
                "latitude": zone["latitude"],
                "longitude": zone["longitude"],
                "predicted_demand": pred["predicted_demand"],
                "raw_ncr_model_prediction": pred["raw_ncr_model_prediction"],
                "demand_level": pred["demand_level"],
                "marker_color": color_map[pred["demand_level"]],
                "context_type": pred["context_type"],
                "available_drivers": available,
                "busy_drivers": busy,
                "assigned_drivers": assigned,
                "supply_gap": round(max(0.0, pred["predicted_demand"] - (available + assigned)), 2),
            }
        )

    hotspots.sort(key=lambda h: h["predicted_demand"], reverse=True)
    return {
        "target_date": target_date,
        "target_hour": int(target_hour),
        "event_type": event_name,
        "model_version": metadata["model_version"],
        "thresholds": metadata["demand_thresholds"],
        "is_validated_on_pune": False,
        "hotspots": hotspots,
    }
