"""SQLAlchemy ORM models for the AI Taxi Fleet Management system."""

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from backend.app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(120), unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=False)
    password_hash = Column(String(256), nullable=False)
    role = Column(String(20), nullable=False, index=True)  # "ADMIN" | "DRIVER"
    is_active = Column(Boolean, default=True, nullable=False)
    token_version = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    driver_profile = relationship("Driver", back_populates="user", uselist=False)
    notifications = relationship("Notification", back_populates="user")


class Zone(Base):
    __tablename__ = "zones"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(40), unique=True, nullable=False, index=True)
    name = Column(String(120), nullable=False, index=True)
    city = Column(String(60), nullable=False, index=True)  # "Pune" | "NCR"
    context_type = Column(String(40), nullable=False)  # "SIMULATED_PUNE" | "HISTORICAL_NCR"
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    base_capacity = Column(Integer, default=10, nullable=False)
    description = Column(Text, nullable=True)

    drivers = relationship("Driver", back_populates="current_zone")
    rides = relationship("Ride", back_populates="pickup_zone")
    predictions = relationship("DemandPrediction", back_populates="zone")
    allocations = relationship("DriverAllocation", back_populates="zone")


class Driver(Base):
    __tablename__ = "drivers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, unique=True)
    driver_code = Column(String(30), unique=True, nullable=False, index=True)
    name = Column(String(120), nullable=False)
    phone = Column(String(30), nullable=False)
    vehicle_type = Column(String(50), nullable=False)
    vehicle_number = Column(String(30), unique=True, nullable=False)
    status = Column(String(20), default="OFFLINE", nullable=False, index=True)  # AVAILABLE | BUSY | OFFLINE
    current_zone_id = Column(Integer, ForeignKey("zones.id", ondelete="SET NULL"), nullable=True, index=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    is_simulated = Column(Boolean, default=True, nullable=False)
    rating = Column(Float, default=4.7, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="driver_profile")
    current_zone = relationship("Zone", back_populates="drivers")
    rides = relationship("Ride", back_populates="driver")
    allocations = relationship("DriverAllocation", back_populates="driver")
    allocation_history = relationship("AllocationHistory", back_populates="driver")


class Ride(Base):
    __tablename__ = "rides"
    __table_args__ = (
        Index("ix_rides_source_date", "data_source", "ride_date"),
        Index("ix_rides_status_source", "booking_status", "data_source"),
    )

    id = Column(Integer, primary_key=True, index=True)
    booking_id = Column(String(50), unique=True, nullable=False, index=True)
    data_source = Column(String(30), nullable=False, index=True)  # "HISTORICAL_NCR" | "SIMULATED_PUNE"
    ride_datetime = Column(DateTime, nullable=False, index=True)
    ride_date = Column(String(10), nullable=False, index=True)  # YYYY-MM-DD
    ride_hour = Column(Integer, nullable=False, index=True)
    pickup_zone_id = Column(Integer, ForeignKey("zones.id", ondelete="SET NULL"), nullable=True, index=True)
    pickup_location_name = Column(String(120), nullable=False, index=True)
    drop_location_name = Column(String(120), nullable=False)
    vehicle_type = Column(String(50), nullable=False)
    booking_status = Column(String(40), nullable=False, index=True)
    ride_distance = Column(Float, nullable=True)
    booking_value = Column(Float, nullable=True)
    driver_id = Column(Integer, ForeignKey("drivers.id", ondelete="SET NULL"), nullable=True, index=True)
    customer_id_ref = Column(String(50), nullable=True)
    event_name = Column(String(60), default="Normal Day", nullable=False)
    driver_rating = Column(Float, nullable=True)
    customer_rating = Column(Float, nullable=True)
    payment_method = Column(String(40), nullable=True)

    pickup_zone = relationship("Zone", back_populates="rides")
    driver = relationship("Driver", back_populates="rides")


class DemandPrediction(Base):
    __tablename__ = "demand_predictions"
    __table_args__ = (
        Index("ix_pred_date_hour_zone", "target_date", "target_hour", "zone_id"),
    )

    id = Column(Integer, primary_key=True, index=True)
    target_date = Column(String(10), nullable=False, index=True)
    target_hour = Column(Integer, nullable=False, index=True)
    zone_id = Column(Integer, ForeignKey("zones.id", ondelete="CASCADE"), nullable=False, index=True)
    zone_name = Column(String(120), nullable=False)
    context_type = Column(String(40), nullable=False)  # "HISTORICAL_NCR_MODEL" | "SIMULATED_PUNE_SCENARIO"
    predicted_demand = Column(Float, nullable=False)
    demand_level = Column(String(20), nullable=False, index=True)  # HIGH | MEDIUM | LOW
    event_type = Column(String(60), default="Normal Day", nullable=False)
    model_version = Column(String(60), nullable=False)
    created_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    zone = relationship("Zone", back_populates="predictions")
    allocations = relationship("DriverAllocation", back_populates="prediction")


class DriverAllocation(Base):
    __tablename__ = "driver_allocations"

    id = Column(Integer, primary_key=True, index=True)
    driver_id = Column(Integer, ForeignKey("drivers.id", ondelete="CASCADE"), nullable=False, index=True)
    zone_id = Column(Integer, ForeignKey("zones.id", ondelete="CASCADE"), nullable=False, index=True)
    prediction_id = Column(Integer, ForeignKey("demand_predictions.id", ondelete="SET NULL"), nullable=True)
    recommended_drivers_needed = Column(Integer, default=1, nullable=False)
    status = Column(String(30), default="RECOMMENDED", nullable=False, index=True)
    # Status values: RECOMMENDED | PENDING_DRIVER | ACCEPTED | REJECTED | ADMIN_REJECTED | COMPLETED
    distance_km = Column(Float, nullable=True)
    reason = Column(Text, nullable=True)
    created_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    driver = relationship("Driver", back_populates="allocations")
    zone = relationship("Zone", back_populates="allocations")
    prediction = relationship("DemandPrediction", back_populates="allocations")
    history_entries = relationship("AllocationHistory", back_populates="allocation", cascade="all, delete-orphan")


class AllocationHistory(Base):
    __tablename__ = "allocation_history"

    id = Column(Integer, primary_key=True, index=True)
    allocation_id = Column(Integer, ForeignKey("driver_allocations.id", ondelete="CASCADE"), nullable=False, index=True)
    driver_id = Column(Integer, ForeignKey("drivers.id", ondelete="CASCADE"), nullable=False, index=True)
    zone_id = Column(Integer, ForeignKey("zones.id", ondelete="CASCADE"), nullable=False, index=True)
    action = Column(String(40), nullable=False, index=True)
    actor_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    allocation = relationship("DriverAllocation", back_populates="history_entries")
    driver = relationship("Driver", back_populates="allocation_history")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(160), nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String(40), default="INFO", nullable=False)
    is_read = Column(Boolean, default=False, nullable=False, index=True)
    related_allocation_id = Column(Integer, ForeignKey("driver_allocations.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="notifications")
