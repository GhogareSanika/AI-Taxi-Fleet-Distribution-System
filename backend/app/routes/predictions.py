"""ML demand prediction routes backed by the trained Random Forest model."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.database import get_db
from backend.app.models.entities import DemandPrediction, User, Zone
from backend.app.schemas.fleet import PredictionGenerateRequest, PredictionOut
from backend.app.services.auth_service import require_admin
from ml.predict_demand import load_model_and_metadata, predict_zone_demand

router = APIRouter(prefix="/api/predictions", tags=["Predictions"])


@router.get("/model-info")
def get_model_info(_admin: User = Depends(require_admin)):
    """Return real evaluation metrics, thresholds, and disclaimer from model_metadata.json."""
    try:
        _, metadata = load_model_and_metadata(
            str(settings.ML_MODEL_PATH), str(settings.ML_METADATA_PATH)
        )
        return metadata
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/zones")
def get_zones_with_latest_predictions(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    zones = db.query(Zone).filter(Zone.city == "Pune").order_by(Zone.id.asc()).all()
    results = []
    for z in zones:
        latest = (
            db.query(DemandPrediction)
            .filter(DemandPrediction.zone_id == z.id)
            .order_by(DemandPrediction.created_at.desc())
            .first()
        )
        results.append(
            {
                "zone_id": z.id,
                "code": z.code,
                "name": z.name,
                "city": z.city,
                "context_type": z.context_type,
                "latitude": z.latitude,
                "longitude": z.longitude,
                "latest_prediction": (
                    {
                        "id": latest.id,
                        "target_date": latest.target_date,
                        "target_hour": latest.target_hour,
                        "predicted_demand": latest.predicted_demand,
                        "demand_level": latest.demand_level,
                        "event_type": latest.event_type,
                        "created_at": latest.created_at,
                    }
                    if latest
                    else None
                ),
            }
        )
    return results


@router.post("/generate")
def generate_demand_predictions(
    payload: PredictionGenerateRequest,
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Run real Random Forest inference for selected date/hour/zone(s) and save to SQLite."""
    try:
        _, metadata = load_model_and_metadata(
            str(settings.ML_MODEL_PATH), str(settings.ML_METADATA_PATH)
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    if payload.zone_id is not None:
        target_zones = db.query(Zone).filter(Zone.id == payload.zone_id).all()
        if not target_zones:
            raise HTTPException(status_code=404, detail="Requested zone not found")
    else:
        target_zones = db.query(Zone).filter(Zone.city == "Pune").order_by(Zone.id.asc()).all()

    generated = []
    for zone in target_zones:
        pred = predict_zone_demand(
            target_date=payload.target_date,
            target_hour=payload.target_hour,
            zone_code=zone.code,
            zone_name=zone.name,
            event_name=payload.event_type,
            model_path=settings.ML_MODEL_PATH,
            metadata_path=settings.ML_METADATA_PATH,
        )
        record = DemandPrediction(
            target_date=payload.target_date,
            target_hour=payload.target_hour,
            zone_id=zone.id,
            zone_name=zone.name,
            context_type=pred["context_type"],
            predicted_demand=pred["predicted_demand"],
            demand_level=pred["demand_level"],
            event_type=pred["event_type"],
            model_version=pred["model_version"],
            created_by_user_id=current_admin.id,
        )
        db.add(record)
        db.flush()
        pred["id"] = record.id
        pred["zone_id"] = zone.id
        generated.append(pred)

    db.commit()

    # Build 24-hour forecast curve for the primary selected zone (or first zone)
    curve_zone = target_zones[0]
    hourly_forecast = []
    for hr in range(24):
        hr_pred = predict_zone_demand(
            target_date=payload.target_date,
            target_hour=hr,
            zone_code=curve_zone.code,
            zone_name=curve_zone.name,
            event_name=payload.event_type,
            model_path=settings.ML_MODEL_PATH,
            metadata_path=settings.ML_METADATA_PATH,
        )
        hourly_forecast.append(
            {
                "hour": f"{hr:02d}:00",
                "hour_num": hr,
                "predicted_demand": hr_pred["predicted_demand"],
                "raw_ncr_prediction": hr_pred["raw_ncr_model_prediction"],
                "demand_level": hr_pred["demand_level"],
            }
        )

    ncr_direct = None
    if payload.ncr_tier:
        ncr_direct = predict_zone_demand(
            target_date=payload.target_date,
            target_hour=payload.target_hour,
            zone_code=payload.ncr_tier,
            zone_name=f"NCR {payload.ncr_tier}",
            event_name=payload.event_type,
            model_path=settings.ML_MODEL_PATH,
            metadata_path=settings.ML_METADATA_PATH,
        )

    return {
        "predictions": generated,
        "hourly_forecast_zone": curve_zone.name,
        "hourly_forecast": hourly_forecast,
        "ncr_direct_prediction": ncr_direct,
        "thresholds": metadata["demand_thresholds"],
        "model_version": metadata["model_version"],
        "is_validated_on_pune": False,
        "validation_disclaimer": metadata["validation_disclaimer"],
    }


@router.get("/history", response_model=list[PredictionOut])
def get_prediction_history(
    target_date: Optional[str] = Query(default=None),
    zone_id: Optional[int] = Query(default=None),
    demand_level: Optional[str] = Query(default=None, pattern="^(HIGH|MEDIUM|LOW)$"),
    limit: int = Query(default=50, ge=1, le=200),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = db.query(DemandPrediction)
    if target_date:
        query = query.filter(DemandPrediction.target_date == target_date)
    if zone_id is not None:
        query = query.filter(DemandPrediction.zone_id == zone_id)
    if demand_level:
        query = query.filter(DemandPrediction.demand_level == demand_level)
    return query.order_by(DemandPrediction.created_at.desc()).limit(limit).all()
