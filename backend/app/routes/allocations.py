"""Driver allocation recommendation, admin approval/rejection, and audit history endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from backend.app.config import settings
from backend.app.database import get_db
from backend.app.models.entities import (
    AllocationHistory,
    Driver,
    DriverAllocation,
    Notification,
    User,
    Zone,
)
from backend.app.schemas.fleet import (
    AllocationDecisionRequest,
    AllocationRecommendRequest,
)
from backend.app.services.auth_service import require_admin
from backend.app.services.fleet_service import (
    ACTIVE_ALLOCATION_STATUSES,
    build_zone_driver_counts,
)
from ml.allocation_engine import generate_allocation_plan
from ml.hotspot_detection import identify_zone_hotspots

router = APIRouter(prefix="/api/allocations", tags=["Allocations"])


@router.post("/recommend")
def recommend_allocations(
    payload: AllocationRecommendRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Run ML hotspot forecast followed by the decoupled driver allocation engine."""
    zone_dicts, drivers_by_zone, driver_dicts, locked_driver_ids = build_zone_driver_counts(db)
    try:
        hotspot_res = identify_zone_hotspots(
            target_date=payload.target_date,
            target_hour=payload.target_hour,
            zones=zone_dicts,
            drivers_by_zone=drivers_by_zone,
            event_name=payload.event_type,
            model_path=settings.ML_MODEL_PATH,
            metadata_path=settings.ML_METADATA_PATH,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    plan = generate_allocation_plan(
        zone_forecasts=hotspot_res["hotspots"],
        drivers=driver_dicts,
        active_allocated_driver_ids=locked_driver_ids,
    )
    return {
        "target_date": payload.target_date,
        "target_hour": payload.target_hour,
        "event_type": payload.event_type,
        "model_version": hotspot_res["model_version"],
        "is_validated_on_pune": False,
        **plan,
    }


@router.post("/approve")
def approve_allocation(
    payload: AllocationDecisionRequest,
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Approve an allocation recommendation, lock driver as PENDING_DRIVER, and notify driver."""
    driver = db.query(Driver).filter(Driver.id == payload.driver_id).first()
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    zone = db.query(Zone).filter(Zone.id == payload.zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="Target zone not found")

    if driver.status != "AVAILABLE":
        raise HTTPException(
            status_code=400,
            detail=f"Driver {driver.driver_code} is currently '{driver.status}' and cannot be allocated",
        )

    existing_active = (
        db.query(DriverAllocation)
        .filter(
            DriverAllocation.driver_id == driver.id,
            DriverAllocation.status.in_(ACTIVE_ALLOCATION_STATUSES),
        )
        .first()
    )
    if existing_active:
        raise HTTPException(
            status_code=409,
            detail=f"Driver {driver.driver_code} already has an active allocation (#{existing_active.id})",
        )

    reason_text = payload.reason or f"Admin approved dispatch to {zone.name}"
    allocation = DriverAllocation(
        driver_id=driver.id,
        zone_id=zone.id,
        prediction_id=payload.prediction_id,
        recommended_drivers_needed=payload.recommended_drivers_needed,
        status="PENDING_DRIVER",
        distance_km=payload.distance_km,
        reason=reason_text,
        created_by_user_id=current_admin.id,
    )
    db.add(allocation)
    db.flush()

    db.add(
        AllocationHistory(
            allocation_id=allocation.id,
            driver_id=driver.id,
            zone_id=zone.id,
            action="ADMIN_APPROVED",
            actor_user_id=current_admin.id,
            notes=reason_text,
        )
    )

    if driver.user_id:
        db.add(
            Notification(
                user_id=driver.user_id,
                title=f"New Zone Allocation: {zone.name}",
                message=f"Fleet Admin assigned you to {zone.name}. Please accept or reject in your Driver Dashboard.",
                notification_type="ALLOCATION_ASSIGNED",
                related_allocation_id=allocation.id,
            )
        )

    db.commit()
    db.refresh(allocation)
    return {
        "allocation_id": allocation.id,
        "driver_id": driver.id,
        "driver_code": driver.driver_code,
        "zone_id": zone.id,
        "zone_name": zone.name,
        "status": allocation.status,
        "message": f"Allocation #{allocation.id} approved and sent to {driver.name}.",
    }


@router.post("/reject")
def reject_allocation_recommendation(
    payload: AllocationDecisionRequest,
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Record an admin rejection of a recommended allocation in audit history."""
    driver = db.query(Driver).filter(Driver.id == payload.driver_id).first()
    zone = db.query(Zone).filter(Zone.id == payload.zone_id).first()
    if not driver or not zone:
        raise HTTPException(status_code=404, detail="Driver or Zone not found")

    reason_text = payload.reason or f"Admin dismissed recommendation for {driver.driver_code} -> {zone.name}"
    allocation = DriverAllocation(
        driver_id=driver.id,
        zone_id=zone.id,
        prediction_id=payload.prediction_id,
        recommended_drivers_needed=payload.recommended_drivers_needed,
        status="ADMIN_REJECTED",
        distance_km=payload.distance_km,
        reason=reason_text,
        created_by_user_id=current_admin.id,
    )
    db.add(allocation)
    db.flush()

    db.add(
        AllocationHistory(
            allocation_id=allocation.id,
            driver_id=driver.id,
            zone_id=zone.id,
            action="ADMIN_REJECTED",
            actor_user_id=current_admin.id,
            notes=reason_text,
        )
    )
    db.commit()
    return {
        "allocation_id": allocation.id,
        "status": allocation.status,
        "message": reason_text,
    }


@router.get("/history")
def get_allocation_history(
    limit: int = Query(default=50, ge=1, le=200),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    allocations = (
        db.query(DriverAllocation)
        .options(joinedload(DriverAllocation.driver), joinedload(DriverAllocation.zone))
        .order_by(DriverAllocation.updated_at.desc())
        .limit(limit)
        .all()
    )
    zones = {z.id: z.name for z in db.query(Zone).all()}
    drivers = {d.id: f"{d.name} ({d.driver_code})" for d in db.query(Driver).all()}
    audit_rows = (
        db.query(AllocationHistory)
        .order_by(AllocationHistory.created_at.desc())
        .limit(limit)
        .all()
    )

    return {
        "allocations": [
            {
                "id": a.id,
                "driver_id": a.driver_id,
                "driver_code": a.driver.driver_code if a.driver else None,
                "driver_name": a.driver.name if a.driver else None,
                "zone_id": a.zone_id,
                "zone_name": a.zone.name if a.zone else None,
                "status": a.status,
                "distance_km": a.distance_km,
                "reason": a.reason,
                "created_at": a.created_at,
                "updated_at": a.updated_at,
            }
            for a in allocations
        ],
        "audit_history": [
            {
                "id": h.id,
                "allocation_id": h.allocation_id,
                "driver": drivers.get(h.driver_id, f"Driver #{h.driver_id}"),
                "zone": zones.get(h.zone_id, f"Zone #{h.zone_id}"),
                "action": h.action,
                "notes": h.notes,
                "created_at": h.created_at,
            }
            for h in audit_rows
        ],
    }
