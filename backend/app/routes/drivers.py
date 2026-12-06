"""Admin driver management and Driver self-service endpoints."""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from backend.app.database import get_db
from backend.app.models.entities import (
    AllocationHistory,
    DemandPrediction,
    Driver,
    DriverAllocation,
    Notification,
    Ride,
    User,
    Zone,
)
from backend.app.schemas.fleet import (
    DriverAllocationActionRequest,
    DriverCreate,
    DriverOut,
    DriverSelfStatusUpdate,
    DriverStatusUpdate,
    DriverUpdate,
    RideStatusUpdate,
)
from backend.app.services.auth_service import hash_password, require_admin, require_driver
from backend.app.services.fleet_service import (
    get_active_allocations_map,
    serialize_driver,
    serialize_ride,
)
from ml.hotspot_detection import identify_zone_hotspots
from backend.app.services.fleet_service import build_zone_driver_counts

router = APIRouter(tags=["Drivers"])


@router.get("/api/drivers", response_model=list[DriverOut])
def list_drivers(
    status_filter: str | None = Query(default=None, alias="status"),
    zone_id: int | None = Query(default=None),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = db.query(Driver).options(joinedload(Driver.current_zone))
    if status_filter:
        query = query.filter(Driver.status == status_filter)
    if zone_id is not None:
        query = query.filter(Driver.current_zone_id == zone_id)
    drivers = query.order_by(Driver.id.asc()).all()
    active_map = get_active_allocations_map(db)
    return [serialize_driver(d, active_map.get(d.id)) for d in drivers]


@router.post("/api/drivers", response_model=DriverOut, status_code=status.HTTP_201_CREATED)
def create_driver(
    payload: DriverCreate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if db.query(Driver).filter(Driver.driver_code == payload.driver_code).first():
        raise HTTPException(status_code=400, detail="Driver code already exists")
    if db.query(Driver).filter(Driver.vehicle_number == payload.vehicle_number).first():
        raise HTTPException(status_code=400, detail="Vehicle number already registered")

    zone = None
    if payload.current_zone_id is not None:
        zone = db.query(Zone).filter(Zone.id == payload.current_zone_id).first()
        if not zone:
            raise HTTPException(status_code=404, detail="Selected zone not found")

    linked_user_id = None
    if payload.email and payload.password:
        email_norm = payload.email.strip().lower()
        if db.query(User).filter(User.email == email_norm).first():
            raise HTTPException(status_code=400, detail="User email already exists")
        user = User(
            email=email_norm,
            full_name=payload.name,
            password_hash=hash_password(payload.password),
            role="DRIVER",
            is_active=True,
        )
        db.add(user)
        db.flush()
        linked_user_id = user.id

    driver = Driver(
        user_id=linked_user_id,
        driver_code=payload.driver_code.strip(),
        name=payload.name.strip(),
        phone=payload.phone.strip(),
        vehicle_type=payload.vehicle_type.strip(),
        vehicle_number=payload.vehicle_number.strip(),
        status=payload.status,
        current_zone_id=zone.id if zone else None,
        latitude=zone.latitude if zone else 18.5204,
        longitude=zone.longitude if zone else 73.8567,
        is_simulated=True,
        rating=payload.rating,
    )
    db.add(driver)
    db.commit()
    db.refresh(driver)
    driver = db.query(Driver).options(joinedload(Driver.current_zone)).filter(Driver.id == driver.id).first()
    return serialize_driver(driver)


@router.put("/api/drivers/{driver_id}", response_model=DriverOut)
def update_driver(
    driver_id: int,
    payload: DriverUpdate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    driver = db.query(Driver).filter(Driver.id == driver_id).first()
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")

    if payload.vehicle_number and payload.vehicle_number != driver.vehicle_number:
        if db.query(Driver).filter(Driver.vehicle_number == payload.vehicle_number).first():
            raise HTTPException(status_code=400, detail="Vehicle number already registered")
        driver.vehicle_number = payload.vehicle_number.strip()

    if payload.name is not None:
        driver.name = payload.name.strip()
    if payload.phone is not None:
        driver.phone = payload.phone.strip()
    if payload.vehicle_type is not None:
        driver.vehicle_type = payload.vehicle_type.strip()
    if payload.status is not None:
        driver.status = payload.status
    if payload.rating is not None:
        driver.rating = payload.rating
    if payload.current_zone_id is not None:
        zone = db.query(Zone).filter(Zone.id == payload.current_zone_id).first()
        if not zone:
            raise HTTPException(status_code=404, detail="Zone not found")
        driver.current_zone_id = zone.id
        driver.latitude = zone.latitude
        driver.longitude = zone.longitude

    db.commit()
    driver = db.query(Driver).options(joinedload(Driver.current_zone)).filter(Driver.id == driver.id).first()
    active_map = get_active_allocations_map(db)
    return serialize_driver(driver, active_map.get(driver.id))


@router.patch("/api/drivers/{driver_id}/status", response_model=DriverOut)
def update_driver_status(
    driver_id: int,
    payload: DriverStatusUpdate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    driver = db.query(Driver).filter(Driver.id == driver_id).first()
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    driver.status = payload.status
    db.commit()
    driver = db.query(Driver).options(joinedload(Driver.current_zone)).filter(Driver.id == driver.id).first()
    active_map = get_active_allocations_map(db)
    return serialize_driver(driver, active_map.get(driver.id))


@router.get("/api/drivers/{driver_id}/history")
def get_driver_allocation_history(
    driver_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    driver = db.query(Driver).filter(Driver.id == driver_id).first()
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    zones = {z.id: z.name for z in db.query(Zone).all()}
    history = (
        db.query(AllocationHistory)
        .filter(AllocationHistory.driver_id == driver_id)
        .order_by(AllocationHistory.created_at.desc())
        .all()
    )
    return [
        {
            "id": h.id,
            "allocation_id": h.allocation_id,
            "zone_name": zones.get(h.zone_id, f"Zone #{h.zone_id}"),
            "action": h.action,
            "notes": h.notes,
            "created_at": h.created_at,
        }
        for h in history
    ]


# ---------------- DRIVER SELF-SERVICE DASHBOARD ENDPOINTS ----------------


def _get_logged_in_driver(db: Session, user: User) -> Driver:
    driver = (
        db.query(Driver)
        .options(joinedload(Driver.current_zone))
        .filter(Driver.user_id == user.id)
        .first()
    )
    if not driver:
        raise HTTPException(status_code=404, detail="No driver profile linked to this user")
    return driver


@router.get("/api/driver/me")
def get_driver_dashboard(
    current_user: User = Depends(require_driver),
    db: Session = Depends(get_db),
):
    driver = _get_logged_in_driver(db, current_user)
    active_alloc = (
        db.query(DriverAllocation)
        .options(joinedload(DriverAllocation.zone))
        .filter(
            DriverAllocation.driver_id == driver.id,
            DriverAllocation.status.in_(["PENDING_DRIVER", "ACCEPTED"]),
        )
        .order_by(DriverAllocation.updated_at.desc())
        .first()
    )

    alloc_history = (
        db.query(DriverAllocation)
        .options(joinedload(DriverAllocation.zone))
        .filter(DriverAllocation.driver_id == driver.id)
        .order_by(DriverAllocation.updated_at.desc())
        .limit(10)
        .all()
    )

    rides = (
        db.query(Ride)
        .filter(Ride.driver_id == driver.id)
        .order_by(Ride.ride_datetime.desc())
        .limit(10)
        .all()
    )

    notifications = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(15)
        .all()
    )

    # Identify top recommended high-demand Pune zone right now
    zone_dicts, drivers_by_zone, _, _ = build_zone_driver_counts(db)
    hotspot_res = identify_zone_hotspots(
        target_date=datetime.now().strftime("%Y-%m-%d"),
        target_hour=datetime.now().hour,
        zones=zone_dicts,
        drivers_by_zone=drivers_by_zone,
    )
    top_hotspot = hotspot_res["hotspots"][0] if hotspot_res["hotspots"] else None

    return {
        "driver": serialize_driver(driver, active_alloc),
        "recommended_high_demand_zone": top_hotspot,
        "active_allocation": (
            {
                "id": active_alloc.id,
                "zone_id": active_alloc.zone_id,
                "zone_name": active_alloc.zone.name if active_alloc.zone else None,
                "zone_code": active_alloc.zone.code if active_alloc.zone else None,
                "status": active_alloc.status,
                "distance_km": active_alloc.distance_km,
                "reason": active_alloc.reason,
                "created_at": active_alloc.created_at,
                "updated_at": active_alloc.updated_at,
            }
            if active_alloc
            else None
        ),
        "allocation_history": [
            {
                "id": a.id,
                "zone_name": a.zone.name if a.zone else None,
                "status": a.status,
                "distance_km": a.distance_km,
                "reason": a.reason,
                "updated_at": a.updated_at,
            }
            for a in alloc_history
        ],
        "rides": [serialize_ride(r) for r in rides],
        "notifications": [
            {
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "notification_type": n.notification_type,
                "is_read": n.is_read,
                "related_allocation_id": n.related_allocation_id,
                "created_at": n.created_at,
            }
            for n in notifications
        ],
    }


@router.patch("/api/driver/status", response_model=DriverOut)
def update_my_status(
    payload: DriverSelfStatusUpdate,
    current_user: User = Depends(require_driver),
    db: Session = Depends(get_db),
):
    driver = _get_logged_in_driver(db, current_user)
    driver.status = payload.status
    db.commit()
    driver = _get_logged_in_driver(db, current_user)
    active_map = get_active_allocations_map(db)
    return serialize_driver(driver, active_map.get(driver.id))


@router.post("/api/driver/allocations/{allocation_id}/respond")
def respond_to_allocation(
    allocation_id: int,
    payload: DriverAllocationActionRequest,
    current_user: User = Depends(require_driver),
    db: Session = Depends(get_db),
):
    driver = _get_logged_in_driver(db, current_user)
    allocation = (
        db.query(DriverAllocation)
        .options(joinedload(DriverAllocation.zone))
        .filter(
            DriverAllocation.id == allocation_id,
            DriverAllocation.driver_id == driver.id,
        )
        .first()
    )
    if not allocation:
        raise HTTPException(status_code=404, detail="Allocation not found for this driver")
    if allocation.status not in ("PENDING_DRIVER", "ACCEPTED"):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot respond to allocation in status '{allocation.status}'",
        )

    if payload.decision == "ACCEPT":
        allocation.status = "ACCEPTED"
        if allocation.zone:
            driver.current_zone_id = allocation.zone_id
            driver.latitude = allocation.zone.latitude
            driver.longitude = allocation.zone.longitude
        if driver.status == "OFFLINE":
            driver.status = "AVAILABLE"
        action_name = "DRIVER_ACCEPTED"
        note_text = payload.notes or f"Driver {driver.driver_code} accepted assignment to {allocation.zone.name}."
    else:
        allocation.status = "REJECTED"
        action_name = "DRIVER_REJECTED"
        note_text = payload.notes or f"Driver {driver.driver_code} declined assignment to {allocation.zone.name}."

    db.add(
        AllocationHistory(
            allocation_id=allocation.id,
            driver_id=driver.id,
            zone_id=allocation.zone_id,
            action=action_name,
            actor_user_id=current_user.id,
            notes=note_text,
        )
    )

    # Notify all admins
    admins = db.query(User).filter(User.role == "ADMIN", User.is_active.is_(True)).all()
    for admin in admins:
        db.add(
            Notification(
                user_id=admin.id,
                title=f"Driver {payload.decision.title()}ed Allocation",
                message=note_text,
                notification_type="ALLOCATION_UPDATE",
                related_allocation_id=allocation.id,
            )
        )

    db.commit()
    return {
        "allocation_id": allocation.id,
        "status": allocation.status,
        "driver_status": driver.status,
        "current_zone_id": driver.current_zone_id,
        "message": note_text,
    }


@router.patch("/api/driver/rides/{ride_id}/status")
def update_driver_ride_status(
    ride_id: int,
    payload: RideStatusUpdate,
    current_user: User = Depends(require_driver),
    db: Session = Depends(get_db),
):
    driver = _get_logged_in_driver(db, current_user)
    ride = db.query(Ride).filter(Ride.id == ride_id, Ride.driver_id == driver.id).first()
    if not ride:
        raise HTTPException(status_code=404, detail="Ride not found for this driver")

    ride.booking_status = payload.booking_status
    if payload.booking_status == "In Progress":
        driver.status = "BUSY"
    elif payload.booking_status in ("Completed", "Cancelled by Driver"):
        driver.status = "AVAILABLE"

    db.commit()
    db.refresh(ride)
    return serialize_ride(ride)
