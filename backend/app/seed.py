"""Idempotent database initialization and seed script.

Creates tables and seeds:
- Demo Admin and Driver accounts (with PBKDF2 hashed passwords)
- 10 Pune pilot demonstration zones (clearly marked SIMULATED_PUNE)
- 12 simulated Pune demonstration drivers (marked is_simulated=True)
- Sample simulated Pune demonstration rides (marked data_source=SIMULATED_PUNE)
- Historical NCR ride records from ml/data/ncr_rides_final_event_dataset_2024.csv
  (marked data_source=HISTORICAL_NCR, kept strictly separate from Pune data)
"""

from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.database import Base, SessionLocal, engine
from backend.app.models.entities import (
    Driver,
    Notification,
    Ride,
    User,
    Zone,
)
from backend.app.services.auth_service import hash_password

PUNE_ZONES = [
    {
        "code": "PUNE-HIN",
        "name": "Hinjewadi IT Park",
        "city": "Pune",
        "context_type": "SIMULATED_PUNE",
        "latitude": 18.5913,
        "longitude": 73.7389,
        "base_capacity": 18,
        "description": "Simulated Pune Pilot Zone — Major IT & Tech Hub (Phase 1-3)",
    },
    {
        "code": "PUNE-KOT",
        "name": "Kothrud",
        "city": "Pune",
        "context_type": "SIMULATED_PUNE",
        "latitude": 18.5074,
        "longitude": 73.8077,
        "base_capacity": 12,
        "description": "Simulated Pune Pilot Zone — West Residential & Educational Hub",
    },
    {
        "code": "PUNE-VIM",
        "name": "Viman Nagar",
        "city": "Pune",
        "context_type": "SIMULATED_PUNE",
        "latitude": 18.5679,
        "longitude": 73.9143,
        "base_capacity": 15,
        "description": "Simulated Pune Pilot Zone — Airport Corridor & Commercial Hub",
    },
    {
        "code": "PUNE-SHV",
        "name": "Shivajinagar",
        "city": "Pune",
        "context_type": "SIMULATED_PUNE",
        "latitude": 18.5308,
        "longitude": 73.8475,
        "base_capacity": 14,
        "description": "Simulated Pune Pilot Zone — Central Transit & Government Hub",
    },
    {
        "code": "PUNE-KOR",
        "name": "Koregaon Park",
        "city": "Pune",
        "context_type": "SIMULATED_PUNE",
        "latitude": 18.5362,
        "longitude": 73.8940,
        "base_capacity": 12,
        "description": "Simulated Pune Pilot Zone — Hospitality & Nightlife District",
    },
    {
        "code": "PUNE-WAK",
        "name": "Wakad",
        "city": "Pune",
        "context_type": "SIMULATED_PUNE",
        "latitude": 18.5987,
        "longitude": 73.7688,
        "base_capacity": 13,
        "description": "Simulated Pune Pilot Zone — Expressway Residential Corridor",
    },
    {
        "code": "PUNE-HAD",
        "name": "Hadapsar Magarpatta",
        "city": "Pune",
        "context_type": "SIMULATED_PUNE",
        "latitude": 18.5158,
        "longitude": 73.9272,
        "base_capacity": 15,
        "description": "Simulated Pune Pilot Zone — East IT Park & Industrial Corridor",
    },
    {
        "code": "PUNE-BAN",
        "name": "Baner",
        "city": "Pune",
        "context_type": "SIMULATED_PUNE",
        "latitude": 18.5590,
        "longitude": 73.7868,
        "base_capacity": 13,
        "description": "Simulated Pune Pilot Zone — High Street & Tech Corridor",
    },
    {
        "code": "PUNE-RLY",
        "name": "Pune Railway Station",
        "city": "Pune",
        "context_type": "SIMULATED_PUNE",
        "latitude": 18.5289,
        "longitude": 73.8744,
        "base_capacity": 16,
        "description": "Simulated Pune Pilot Zone — Intercity Rail Transit Terminal",
    },
    {
        "code": "PUNE-SWA",
        "name": "Swargate",
        "city": "Pune",
        "context_type": "SIMULATED_PUNE",
        "latitude": 18.5018,
        "longitude": 73.8636,
        "base_capacity": 12,
        "description": "Simulated Pune Pilot Zone — South Bus & Metro Interchange",
    },
]

DEMO_DRIVERS = [
    ("DRV-101", "Rohan Kulkarni", "+91-98230-10101", "Go Sedan", "MH-12-PQ-4101", "AVAILABLE", "PUNE-KOT", 4.9, "driver@taxifleet.com"),
    ("DRV-102", "Aarav Deshmukh", "+91-98230-10102", "Go Mini", "MH-12-PQ-4102", "AVAILABLE", "PUNE-SHV", 4.8, "driver2@taxifleet.com"),
    ("DRV-103", "Vikram Joshi", "+91-98230-10103", "Premier Sedan", "MH-12-PQ-4103", "BUSY", "PUNE-HIN", 4.7, "driver3@taxifleet.com"),
    ("DRV-104", "Snehal Patil", "+91-98230-10104", "Auto", "MH-12-PQ-4104", "AVAILABLE", "PUNE-SWA", 4.8, None),
    ("DRV-105", "Pratik Shinde", "+91-98230-10105", "Go Sedan", "MH-12-PQ-4105", "AVAILABLE", "PUNE-BAN", 4.6, None),
    ("DRV-106", "Nikhil Pawar", "+91-98230-10106", "Uber XL", "MH-12-PQ-4106", "BUSY", "PUNE-VIM", 4.9, None),
    ("DRV-107", "Siddharth Gokhale", "+91-98230-10107", "Go Mini", "MH-12-PQ-4107", "AVAILABLE", "PUNE-WAK", 4.5, None),
    ("DRV-108", "Omkar Bhosale", "+91-98230-10108", "Auto", "MH-12-PQ-4108", "OFFLINE", "PUNE-KOT", 4.4, None),
    ("DRV-109", "Mayur Jadhav", "+91-98230-10109", "Go Sedan", "MH-12-PQ-4109", "BUSY", "PUNE-RLY", 4.7, None),
    ("DRV-110", "Kiran More", "+91-98230-10110", "Premier Sedan", "MH-12-PQ-4110", "AVAILABLE", "PUNE-KOR", 4.8, None),
    ("DRV-111", "Tejas Chavan", "+91-98230-10111", "Bike", "MH-12-PQ-4111", "BUSY", "PUNE-HAD", 4.6, None),
    ("DRV-112", "Saurabh Mane", "+91-98230-10112", "Go Mini", "MH-12-PQ-4112", "OFFLINE", "PUNE-SWA", 4.5, None),
]


def _get_or_create_user(db: Session, email: str, full_name: str, password: str, role: str) -> User:
    normalized = email.strip().lower()
    user = db.query(User).filter(User.email == normalized).first()
    if user:
        return user
    user = User(
        email=normalized,
        full_name=full_name,
        password_hash=hash_password(password),
        role=role,
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user


def seed_core_entities(db: Session) -> dict:
    """Seed users, Pune zones, demo drivers, simulated Pune rides, and initial notifications."""
    admin_user = _get_or_create_user(
        db, "admin@taxifleet.com", "Fleet Administrator", "admin123", "ADMIN"
    )
    primary_driver_user = _get_or_create_user(
        db, "driver@taxifleet.com", "Rohan Kulkarni", "driver123", "DRIVER"
    )
    driver2_user = _get_or_create_user(
        db, "driver2@taxifleet.com", "Aarav Deshmukh", "driver123", "DRIVER"
    )
    driver3_user = _get_or_create_user(
        db, "driver3@taxifleet.com", "Vikram Joshi", "driver123", "DRIVER"
    )
    user_by_email = {
        "driver@taxifleet.com": primary_driver_user,
        "driver2@taxifleet.com": driver2_user,
        "driver3@taxifleet.com": driver3_user,
    }

    zones_by_code: dict[str, Zone] = {}
    for z_data in PUNE_ZONES:
        zone = db.query(Zone).filter(Zone.code == z_data["code"]).first()
        if not zone:
            zone = Zone(**z_data)
            db.add(zone)
            db.flush()
        zones_by_code[zone.code] = zone

    drivers_by_code: dict[str, Driver] = {}
    for idx, (code, name, phone, vtype, vnum, status_val, zone_code, rating, email) in enumerate(DEMO_DRIVERS):
        driver = db.query(Driver).filter(Driver.driver_code == code).first()
        if not driver:
            zone = zones_by_code[zone_code]
            offset = (idx % 5 - 2) * 0.0025
            linked_user = user_by_email.get(email) if email else None
            driver = Driver(
                user_id=linked_user.id if linked_user else None,
                driver_code=code,
                name=name,
                phone=phone,
                vehicle_type=vtype,
                vehicle_number=vnum,
                status=status_val,
                current_zone_id=zone.id,
                latitude=round(zone.latitude + offset, 6),
                longitude=round(zone.longitude - offset, 6),
                is_simulated=True,
                rating=rating,
            )
            db.add(driver)
            db.flush()
        drivers_by_code[code] = driver

    # Seed simulated Pune rides if none exist yet
    pune_ride_count = (
        db.query(func.count(Ride.id))
        .filter(Ride.data_source == "SIMULATED_PUNE")
        .scalar()
        or 0
    )
    if pune_ride_count == 0:
        now = datetime.now().replace(minute=0, second=0, microsecond=0)
        sim_rides = [
            ("PUNE-SIM-1001", "PUNE-KOT", "Shivajinagar", "Go Sedan", "Completed", 7.4, 245.0, "DRV-101", "Normal Day", 4.9, "UPI", -3),
            ("PUNE-SIM-1002", "PUNE-HIN", "Baner", "Premier Sedan", "Completed", 8.2, 310.0, "DRV-103", "Normal Day", 4.8, "Card", -2),
            ("PUNE-SIM-1003", "PUNE-VIM", "Koregaon Park", "Uber XL", "In Progress", 6.1, 280.0, "DRV-106", "Normal Day", None, "UPI", 0),
            ("PUNE-SIM-1004", "PUNE-RLY", "Hinjewadi IT Park", "Go Sedan", "In Progress", 16.5, 520.0, "DRV-109", "Normal Day", None, "UPI", 0),
            ("PUNE-SIM-1005", "PUNE-HAD", "Viman Nagar", "Bike", "Completed", 9.8, 130.0, "DRV-111", "Normal Day", 4.7, "Cash", -4),
            ("PUNE-SIM-1006", "PUNE-BAN", "Wakad", "Go Sedan", "Completed", 5.2, 175.0, "DRV-105", "Normal Day", 4.6, "UPI", -5),
            ("PUNE-SIM-1007", "PUNE-HIN", "Pune Railway Station", "Go Mini", "No Driver Found", 17.0, None, None, "Peak Commute", None, None, -1),
            ("PUNE-SIM-1008", "PUNE-KOR", "Viman Nagar", "Premier Sedan", "Completed", 4.8, 210.0, "DRV-110", "Normal Day", 4.9, "Debit Card", -6),
            ("PUNE-SIM-1009", "PUNE-SWA", "Kothrud", "Auto", "Cancelled by Customer", 5.9, None, "DRV-104", "Normal Day", None, None, -2),
            ("PUNE-SIM-1010", "PUNE-SHV", "Hinjewadi IT Park", "Go Mini", "Assigned", 14.3, 410.0, "DRV-101", "Peak Commute", None, "UPI", 0),
            ("PUNE-SIM-1011", "PUNE-WAK", "Baner", "Go Mini", "Completed", 6.5, 195.0, "DRV-107", "Normal Day", 4.5, "UPI", -7),
            ("PUNE-SIM-1012", "PUNE-HIN", "Shivajinagar", "Go Sedan", "Cancelled by Driver", 13.8, None, "DRV-103", "Peak Commute", None, None, -8),
        ]
        for (
            bid,
            zcode,
            drop_loc,
            vtype,
            status_val,
            dist,
            val,
            dcode,
            event_name,
            rating,
            pay,
            hr_offset,
        ) in sim_rides:
            dt = now + timedelta(hours=hr_offset)
            zone = zones_by_code[zcode]
            drv = drivers_by_code.get(dcode) if dcode else None
            db.add(
                Ride(
                    booking_id=bid,
                    data_source="SIMULATED_PUNE",
                    ride_datetime=dt,
                    ride_date=dt.strftime("%Y-%m-%d"),
                    ride_hour=dt.hour,
                    pickup_zone_id=zone.id,
                    pickup_location_name=zone.name,
                    drop_location_name=drop_loc,
                    vehicle_type=vtype,
                    booking_status=status_val,
                    ride_distance=dist,
                    booking_value=val,
                    driver_id=drv.id if drv else None,
                    customer_id_ref=f"PUNE-CUST-{bid[-4:]}",
                    event_name=event_name,
                    driver_rating=rating,
                    customer_rating=rating,
                    payment_method=pay,
                )
            )

    # Initial notifications if none exist
    notif_count = db.query(func.count(Notification.id)).scalar() or 0
    if notif_count == 0:
        db.add(
            Notification(
                user_id=admin_user.id,
                title="Pune Pilot Simulation Ready",
                message="10 Pune pilot zones and 12 simulated drivers initialized. Historical NCR dataset is kept separate for ML modeling.",
                notification_type="SYSTEM",
            )
        )
        db.add(
            Notification(
                user_id=primary_driver_user.id,
                title="Welcome to Pune Fleet Pilot",
                message="You are online-ready in Kothrud (DRV-101). Watch this panel for zone allocation requests from Fleet Admin.",
                notification_type="INFO",
            )
        )

    db.commit()
    return {
        "admin_user_id": admin_user.id,
        "driver_user_id": primary_driver_user.id,
        "pune_zones": len(zones_by_code),
        "pune_drivers": len(drivers_by_code),
    }


def seed_historical_ncr_rides(dataset_path: Path | None = None, batch_size: int = 10000) -> int:
    """Bulk-import historical NCR rides from CSV once (idempotent)."""
    csv_path = dataset_path or settings.ML_DATASET_PATH
    if not csv_path.exists():
        return 0

    with SessionLocal() as db:
        existing = (
            db.query(func.count(Ride.id))
            .filter(Ride.data_source == "HISTORICAL_NCR")
            .scalar()
            or 0
        )
        if existing > 0:
            return existing

    usecols = [
        "datetime",
        "Date",
        "hour",
        "Event",
        "Booking ID",
        "Booking Status",
        "Customer ID",
        "Vehicle Type",
        "Pickup Location",
        "Drop Location",
        "Ride Distance",
        "Booking Value",
        "Driver Ratings",
        "Customer Rating",
        "Payment Method",
    ]
    df = pd.read_csv(csv_path, usecols=usecols)
    df["Booking ID"] = df["Booking ID"].astype(str).str.strip().str.strip('"')
    df["Customer ID"] = df["Customer ID"].astype(str).str.strip().str.strip('"')
    # Ensure booking_id uniqueness even if dataset contains duplicate booking IDs
    dup_mask = df["Booking ID"].duplicated(keep="first")
    if dup_mask.any():
        df.loc[dup_mask, "Booking ID"] = (
            df.loc[dup_mask, "Booking ID"] + "-" + df.index[dup_mask].astype(str)
        )

    parsed_dt = pd.to_datetime(df["datetime"], errors="coerce").fillna(pd.Timestamp("2024-01-01"))
    df["_dt"] = parsed_dt.dt.to_pydatetime()

    def _clean_float(val):
        return None if pd.isna(val) else float(val)

    def _clean_str(val):
        return None if pd.isna(val) else str(val)

    total_inserted = 0
    with engine.begin() as conn:
        for start in range(0, len(df), batch_size):
            chunk = df.iloc[start : start + batch_size]
            records = [
                {
                    "booking_id": row["Booking ID"],
                    "data_source": "HISTORICAL_NCR",
                    "ride_datetime": row["_dt"],
                    "ride_date": str(row["Date"]),
                    "ride_hour": int(row["hour"]),
                    "pickup_zone_id": None,
                    "pickup_location_name": str(row["Pickup Location"]),
                    "drop_location_name": str(row["Drop Location"]),
                    "vehicle_type": str(row["Vehicle Type"]),
                    "booking_status": str(row["Booking Status"]),
                    "ride_distance": _clean_float(row["Ride Distance"]),
                    "booking_value": _clean_float(row["Booking Value"]),
                    "driver_id": None,
                    "customer_id_ref": row["Customer ID"],
                    "event_name": str(row["Event"]),
                    "driver_rating": _clean_float(row["Driver Ratings"]),
                    "customer_rating": _clean_float(row["Customer Rating"]),
                    "payment_method": _clean_str(row["Payment Method"]),
                }
                for row in chunk.to_dict(orient="records")
            ]
            conn.execute(Ride.__table__.insert(), records)
            total_inserted += len(records)

    return total_inserted


def init_and_seed_database(include_ncr_csv: bool = True) -> dict:
    """Create database schema and seed demo + historical data idempotently."""
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        summary = seed_core_entities(db)

    ncr_count = seed_historical_ncr_rides() if include_ncr_csv else 0
    summary["historical_ncr_rides"] = ncr_count
    return summary


if __name__ == "__main__":
    result = init_and_seed_database(include_ncr_csv=True)
    print("Database initialized and seeded:", result)
