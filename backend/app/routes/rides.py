"""Ride management endpoints supporting search, filters, pagination, and source separation."""

import math
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from backend.app.database import get_db
from backend.app.models.entities import Ride, User, Zone
from backend.app.schemas.fleet import RideListResponse, RideOut
from backend.app.services.auth_service import require_admin
from backend.app.services.fleet_service import serialize_ride

router = APIRouter(prefix="/api/rides", tags=["Rides"])


@router.get("/filters")
def get_ride_filter_options(
    data_source: str = Query(default="ALL", pattern="^(ALL|HISTORICAL_NCR|SIMULATED_PUNE)$"),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    base = db.query(Ride)
    if data_source != "ALL":
        base = base.filter(Ride.data_source == data_source)

    statuses = [
        row[0]
        for row in base.with_entities(Ride.booking_status).distinct().order_by(Ride.booking_status).all()
    ]
    top_locations = [
        row[0]
        for row in base.with_entities(Ride.pickup_location_name, func.count(Ride.id))
        .group_by(Ride.pickup_location_name)
        .order_by(func.count(Ride.id).desc())
        .limit(40)
        .all()
    ]
    pune_zones = [
        {"id": z.id, "name": z.name, "code": z.code}
        for z in db.query(Zone).filter(Zone.city == "Pune").order_by(Zone.name).all()
    ]
    return {
        "booking_statuses": statuses,
        "pickup_locations": top_locations,
        "pune_zones": pune_zones,
    }


@router.get("", response_model=RideListResponse)
def list_rides(
    q: str | None = Query(default=None),
    data_source: str = Query(default="ALL", pattern="^(ALL|HISTORICAL_NCR|SIMULATED_PUNE)$"),
    date: str | None = Query(default=None),
    pickup_location: str | None = Query(default=None),
    booking_status: str | None = Query(default=None),
    zone_id: int | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=5, le=100),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = db.query(Ride).options(joinedload(Ride.driver))
    if data_source != "ALL":
        query = query.filter(Ride.data_source == data_source)
    if date:
        query = query.filter(Ride.ride_date == date)
    if pickup_location:
        query = query.filter(Ride.pickup_location_name == pickup_location)
    if booking_status:
        query = query.filter(Ride.booking_status == booking_status)
    if zone_id is not None:
        query = query.filter(Ride.pickup_zone_id == zone_id)
    if q and q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Ride.booking_id.ilike(like),
                Ride.pickup_location_name.ilike(like),
                Ride.drop_location_name.ilike(like),
                Ride.vehicle_type.ilike(like),
                Ride.customer_id_ref.ilike(like),
            )
        )

    total = query.count()
    total_pages = max(1, math.ceil(total / page_size))
    rows = (
        query.order_by(Ride.data_source.desc(), Ride.ride_datetime.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return RideListResponse(
        items=[serialize_ride(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{ride_id}", response_model=RideOut)
def get_ride_detail(
    ride_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    ride = db.query(Ride).options(joinedload(Ride.driver)).filter(Ride.id == ride_id).first()
    if not ride:
        raise HTTPException(status_code=404, detail="Ride not found")
    return serialize_ride(ride)
