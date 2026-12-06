"""Hotspot detection endpoints for Leaflet/OpenStreetMap visualization."""

from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.database import get_db
from backend.app.models.entities import User, Zone
from backend.app.schemas.fleet import ZoneOut
from backend.app.services.auth_service import require_admin
from backend.app.services.fleet_service import build_zone_driver_counts
from ml.hotspot_detection import identify_zone_hotspots

router = APIRouter(prefix="/api/hotspots", tags=["Hotspots"])


@router.get("/zones", response_model=list[ZoneOut])
def get_all_zones(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return db.query(Zone).order_by(Zone.id.asc()).all()


@router.get("")
def get_demand_hotspots(
    target_date: Optional[str] = Query(default=None),
    target_hour: Optional[int] = Query(default=None, ge=0, le=23),
    demand_level: Optional[str] = Query(default=None, pattern="^(HIGH|MEDIUM|LOW)$"),
    event_type: str = Query(default="Normal Day"),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    eff_date = target_date or datetime.now().strftime("%Y-%m-%d")
    eff_hour = target_hour if target_hour is not None else 18
    zone_dicts, drivers_by_zone, _, _ = build_zone_driver_counts(db)

    try:
        result = identify_zone_hotspots(
            target_date=eff_date,
            target_hour=eff_hour,
            zones=zone_dicts,
            drivers_by_zone=drivers_by_zone,
            event_name=event_type,
            model_path=settings.ML_MODEL_PATH,
            metadata_path=settings.ML_METADATA_PATH,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    if demand_level:
        result["hotspots"] = [
            h for h in result["hotspots"] if h["demand_level"] == demand_level
        ]
    return result
