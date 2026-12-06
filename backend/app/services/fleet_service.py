"""Shared database and ML orchestration helpers for fleet, hotspots, and allocations."""

from typing import Optional
from sqlalchemy.orm import Session, joinedload

from backend.app.models.entities import (
    Driver,
    DriverAllocation,
    Ride,
    Zone,
)
from backend.app.schemas.fleet import DriverOut, RideOut

ACTIVE_ALLOCATION_STATUSES = ("PENDING_DRIVER", "ACCEPTED")


def get_active_allocations_map(db: Session) -> dict[int, DriverAllocation]:
    """Return mapping of driver_id -> active DriverAllocation (PENDING_DRIVER or ACCEPTED)."""
    rows = (
        db.query(DriverAllocation)
        .options(joinedload(DriverAllocation.zone))
        .filter(DriverAllocation.status.in_(ACTIVE_ALLOCATION_STATUSES))
        .order_by(DriverAllocation.updated_at.desc())
        .all()
    )
    mapping: dict[int, DriverAllocation] = {}
    for row in rows:
        if row.driver_id not in mapping:
            mapping[row.driver_id] = row
    return mapping


def serialize_driver(
    driver: Driver,
    active_alloc: Optional[DriverAllocation] = None,
) -> DriverOut:
    return DriverOut(
        id=driver.id,
        driver_code=driver.driver_code,
        name=driver.name,
        phone=driver.phone,
        vehicle_type=driver.vehicle_type,
        vehicle_number=driver.vehicle_number,
        status=driver.status,
        current_zone_id=driver.current_zone_id,
        current_zone_name=driver.current_zone.name if driver.current_zone else None,
        latitude=driver.latitude,
        longitude=driver.longitude,
        is_simulated=driver.is_simulated,
        rating=driver.rating,
        active_allocation_status=active_alloc.status if active_alloc else None,
        active_allocation_zone=active_alloc.zone.name if (active_alloc and active_alloc.zone) else None,
        updated_at=driver.updated_at,
    )


def serialize_ride(ride: Ride) -> RideOut:
    return RideOut(
        id=ride.id,
        booking_id=ride.booking_id,
        data_source=ride.data_source,
        ride_datetime=ride.ride_datetime,
        ride_date=ride.ride_date,
        ride_hour=ride.ride_hour,
        pickup_zone_id=ride.pickup_zone_id,
        pickup_location_name=ride.pickup_location_name,
        drop_location_name=ride.drop_location_name,
        vehicle_type=ride.vehicle_type,
        booking_status=ride.booking_status,
        ride_distance=ride.ride_distance,
        booking_value=ride.booking_value,
        driver_id=ride.driver_id,
        driver_code=ride.driver.driver_code if ride.driver else None,
        driver_name=ride.driver.name if ride.driver else None,
        customer_id_ref=ride.customer_id_ref,
        event_name=ride.event_name,
        driver_rating=ride.driver_rating,
        customer_rating=ride.customer_rating,
        payment_method=ride.payment_method,
    )


def build_zone_driver_counts(db: Session) -> tuple[list[dict], dict[int, dict], list[dict], list[int]]:
    """Load Pune zones, drivers, zone-level driver counts, and active locked driver IDs."""
    zones = db.query(Zone).filter(Zone.city == "Pune").order_by(Zone.id.asc()).all()
    drivers = db.query(Driver).options(joinedload(Driver.current_zone)).all()
    active_map = get_active_allocations_map(db)

    drivers_by_zone: dict[int, dict] = {
        z.id: {"available_drivers": 0, "busy_drivers": 0, "assigned_drivers": 0}
        for z in zones
    }
    driver_dicts: list[dict] = []
    for drv in drivers:
        if drv.current_zone_id in drivers_by_zone:
            if drv.status == "AVAILABLE":
                drivers_by_zone[drv.current_zone_id]["available_drivers"] += 1
            elif drv.status == "BUSY":
                drivers_by_zone[drv.current_zone_id]["busy_drivers"] += 1

        active_alloc = active_map.get(drv.id)
        if active_alloc and active_alloc.zone_id in drivers_by_zone:
            drivers_by_zone[active_alloc.zone_id]["assigned_drivers"] += 1

        driver_dicts.append(
            {
                "id": drv.id,
                "driver_code": drv.driver_code,
                "name": drv.name,
                "status": drv.status,
                "current_zone_id": drv.current_zone_id,
                "current_zone_name": drv.current_zone.name if drv.current_zone else "Unassigned",
                "latitude": drv.latitude,
                "longitude": drv.longitude,
                "active_target_zone_id": active_alloc.zone_id if active_alloc else None,
            }
        )

    zone_dicts = [
        {
            "id": z.id,
            "code": z.code,
            "name": z.name,
            "city": z.city,
            "latitude": z.latitude,
            "longitude": z.longitude,
        }
        for z in zones
    ]
    return zone_dicts, drivers_by_zone, driver_dicts, list(active_map.keys())
