"""Admin dashboard statistics, analytics charts, and recent activity endpoints."""

from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from backend.app.database import get_db
from backend.app.models.entities import (
    AllocationHistory,
    DemandPrediction,
    Driver,
    DriverAllocation,
    Ride,
    User,
    Zone,
)
from backend.app.services.auth_service import require_admin
from backend.app.services.fleet_service import build_zone_driver_counts
from ml.hotspot_detection import identify_zone_hotspots
from ml.predict_demand import predict_zone_demand

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/stats")
def get_dashboard_stats(
    data_source: str = Query(default="ALL", pattern="^(ALL|HISTORICAL_NCR|SIMULATED_PUNE)$"),
    target_date: Optional[str] = Query(default=None),
    target_hour: Optional[int] = Query(default=None, ge=0, le=23),
    zone_id: Optional[int] = Query(default=None),
    demand_level: Optional[str] = Query(default=None, pattern="^(HIGH|MEDIUM|LOW)$"),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Return dynamic summary cards and recent activity feeds from SQLite and ML predictions."""
    total_drivers = db.query(func.count(Driver.id)).scalar() or 0
    available_drivers = db.query(func.count(Driver.id)).filter(Driver.status == "AVAILABLE").scalar() or 0
    busy_drivers = db.query(func.count(Driver.id)).filter(Driver.status == "BUSY").scalar() or 0
    offline_drivers = db.query(func.count(Driver.id)).filter(Driver.status == "OFFLINE").scalar() or 0

    ride_query = db.query(Ride)
    if data_source != "ALL":
        ride_query = ride_query.filter(Ride.data_source == data_source)
    if target_date and data_source == "HISTORICAL_NCR":
        ride_query = ride_query.filter(Ride.ride_date == target_date)
    if zone_id is not None:
        ride_query = ride_query.filter(Ride.pickup_zone_id == zone_id)

    total_rides = ride_query.count()
    completed_rides = ride_query.filter(Ride.booking_status == "Completed").count()
    cancelled_rides = ride_query.filter(
        Ride.booking_status.in_(["Cancelled by Driver", "Cancelled by Customer", "No Driver Found", "Incomplete"])
    ).count()

    # Live ML predictions for Pune demonstration zones at selected or current date/hour
    eff_date = target_date or datetime.now().strftime("%Y-%m-%d")
    eff_hour = target_hour if target_hour is not None else 18

    zone_dicts, drivers_by_zone, _, _ = build_zone_driver_counts(db)
    if zone_id is not None:
        zone_dicts = [z for z in zone_dicts if z["id"] == zone_id]

    hotspot_res = identify_zone_hotspots(
        target_date=eff_date,
        target_hour=eff_hour,
        zones=zone_dicts,
        drivers_by_zone=drivers_by_zone,
    )
    hotspots = hotspot_res["hotspots"]
    if demand_level:
        hotspots = [h for h in hotspots if h["demand_level"] == demand_level]

    predicted_taxi_demand = round(sum(h["predicted_demand"] for h in hotspots), 2)
    high_demand_zones = sum(1 for h in hotspots if h["demand_level"] == "HIGH")

    # Recent activity feeds
    recent_rides_rows = (
        db.query(Ride)
        .order_by(Ride.data_source.desc(), Ride.ride_datetime.desc())
        .limit(8)
        .all()
    )
    recent_rides = [
        {
            "id": r.id,
            "booking_id": r.booking_id,
            "data_source": r.data_source,
            "pickup": r.pickup_location_name,
            "drop": r.drop_location_name,
            "booking_status": r.booking_status,
            "ride_date": r.ride_date,
            "ride_hour": r.ride_hour,
            "booking_value": r.booking_value,
        }
        for r in recent_rides_rows
    ]

    recent_drivers_rows = (
        db.query(Driver)
        .options(joinedload(Driver.current_zone))
        .order_by(Driver.updated_at.desc())
        .limit(6)
        .all()
    )
    recent_driver_updates = [
        {
            "id": d.id,
            "driver_code": d.driver_code,
            "name": d.name,
            "status": d.status,
            "zone": d.current_zone.name if d.current_zone else "Unassigned",
            "updated_at": d.updated_at,
        }
        for d in recent_drivers_rows
    ]

    recent_alloc_rows = (
        db.query(AllocationHistory)
        .order_by(AllocationHistory.created_at.desc())
        .limit(8)
        .all()
    )
    zones_lookup = {z.id: z.name for z in db.query(Zone).all()}
    drivers_lookup = {d.id: f"{d.name} ({d.driver_code})" for d in db.query(Driver).all()}
    recent_allocations = [
        {
            "id": a.id,
            "allocation_id": a.allocation_id,
            "driver": drivers_lookup.get(a.driver_id, f"Driver #{a.driver_id}"),
            "zone": zones_lookup.get(a.zone_id, f"Zone #{a.zone_id}"),
            "action": a.action,
            "notes": a.notes,
            "created_at": a.created_at,
        }
        for a in recent_alloc_rows
    ]

    latest_pred_rows = (
        db.query(DemandPrediction)
        .order_by(DemandPrediction.created_at.desc())
        .limit(8)
        .all()
    )
    latest_predictions = [
        {
            "id": p.id,
            "zone_name": p.zone_name,
            "target_date": p.target_date,
            "target_hour": p.target_hour,
            "predicted_demand": p.predicted_demand,
            "demand_level": p.demand_level,
            "context_type": p.context_type,
            "created_at": p.created_at,
        }
        for p in latest_pred_rows
    ]

    return {
        "summary": {
            "total_drivers": total_drivers,
            "available_drivers": available_drivers,
            "busy_drivers": busy_drivers,
            "offline_drivers": offline_drivers,
            "total_rides": total_rides,
            "completed_rides": completed_rides,
            "cancelled_rides": cancelled_rides,
            "predicted_taxi_demand": predicted_taxi_demand,
            "high_demand_zones": high_demand_zones,
        },
        "context_info": {
            "data_source_filter": data_source,
            "prediction_date": eff_date,
            "prediction_hour": eff_hour,
            "model_version": hotspot_res["model_version"],
            "is_validated_on_pune": False,
        },
        "recent_activity": {
            "recent_rides": recent_rides,
            "recent_driver_updates": recent_driver_updates,
            "recent_allocations": recent_allocations,
            "latest_predictions": latest_predictions,
        },
    }


@router.get("/analytics")
def get_dashboard_analytics(
    data_source: str = Query(default="HISTORICAL_NCR", pattern="^(ALL|HISTORICAL_NCR|SIMULATED_PUNE)$"),
    target_date: Optional[str] = Query(default=None),
    zone_id: Optional[int] = Query(default=None),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Return Recharts-compatible analytics datasets from SQLite and the Random Forest model."""
    base_filter = []
    if data_source != "ALL":
        base_filter.append(Ride.data_source == data_source)
    if target_date:
        base_filter.append(Ride.ride_date == target_date)
    if zone_id is not None:
        base_filter.append(Ride.pickup_zone_id == zone_id)

    # 1. Hourly taxi demand
    hourly_rows = (
        db.query(Ride.ride_hour, func.count(Ride.id))
        .filter(*base_filter)
        .group_by(Ride.ride_hour)
        .order_by(Ride.ride_hour.asc())
        .all()
    )
    hourly_map = {int(h): int(c) for h, c in hourly_rows}
    hourly_demand = [{"hour": f"{h:02d}:00", "hour_num": h, "rides": hourly_map.get(h, 0)} for h in range(24)]

    # 2. Daily demand trends (latest 20 days with data)
    daily_rows = (
        db.query(Ride.ride_date, func.count(Ride.id))
        .filter(*base_filter)
        .group_by(Ride.ride_date)
        .order_by(Ride.ride_date.desc())
        .limit(20)
        .all()
    )
    daily_demand = [
        {"date": d, "rides": int(c)} for d, c in reversed(daily_rows)
    ]

    # 3. Demand by pickup location (top 10)
    loc_rows = (
        db.query(Ride.pickup_location_name, func.count(Ride.id))
        .filter(*base_filter)
        .group_by(Ride.pickup_location_name)
        .order_by(func.count(Ride.id).desc())
        .limit(10)
        .all()
    )
    demand_by_location = [{"location": loc, "rides": int(c)} for loc, c in loc_rows]

    # 4. Completed vs cancelled breakdown
    status_rows = (
        db.query(Ride.booking_status, func.count(Ride.id))
        .filter(*base_filter)
        .group_by(Ride.booking_status)
        .all()
    )
    completed_vs_cancelled = [{"status": s, "count": int(c)} for s, c in status_rows]

    # 5. Driver availability distribution
    drv_rows = db.query(Driver.status, func.count(Driver.id)).group_by(Driver.status).all()
    driver_availability = [{"status": s, "count": int(c)} for s, c in drv_rows]

    # 6. Predicted vs Historical NCR Hourly Average (strictly comparable NCR context)
    ncr_days = (
        db.query(func.count(func.distinct(Ride.ride_date)))
        .filter(Ride.data_source == "HISTORICAL_NCR")
        .scalar()
        or 1
    )
    ncr_hourly_rows = (
        db.query(Ride.ride_hour, func.count(Ride.id))
        .filter(Ride.data_source == "HISTORICAL_NCR")
        .group_by(Ride.ride_hour)
        .all()
    )
    ncr_hourly_avg = {
        int(h): round((int(c) / float(ncr_days)) / 5.0, 2)  # per zone-tier average
        for h, c in ncr_hourly_rows
    }
    cmp_date = target_date or "2024-08-23"
    predicted_vs_historical = []
    for h in range(24):
        pred_tier = predict_zone_demand(
            target_date=cmp_date,
            target_hour=h,
            zone_code="Tier3_Mid",
            zone_name="NCR Tier3 Mid",
            event_name="Normal Day",
        )
        predicted_vs_historical.append(
            {
                "hour": f"{h:02d}:00",
                "historical_ncr_tier_avg": ncr_hourly_avg.get(h, 0.0),
                "rf_predicted_ncr_tier": pred_tier["predicted_demand"],
            }
        )

    return {
        "data_source": data_source,
        "hourly_demand": hourly_demand,
        "daily_demand": daily_demand,
        "demand_by_location": demand_by_location,
        "completed_vs_cancelled": completed_vs_cancelled,
        "driver_availability": driver_availability,
        "predicted_vs_historical": predicted_vs_historical,
        "comparison_note": (
            "Predicted vs. Historical compares NCR historical average hourly rides per zone tier "
            "against the NCR-trained Random Forest model (Tier3_Mid) for comparability."
        ),
    }
