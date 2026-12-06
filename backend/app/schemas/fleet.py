"""Pydantic request and response schemas for fleet, ML predictions, hotspots, and allocations."""

from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


class ZoneOut(BaseModel):
    id: int
    code: str
    name: str
    city: str
    context_type: str
    latitude: float
    longitude: float
    base_capacity: int
    description: Optional[str] = None

    model_config = {"from_attributes": True}


class DriverCreate(BaseModel):
    driver_code: str = Field(..., min_length=3, max_length=30)
    name: str = Field(..., min_length=2, max_length=120)
    phone: str = Field(..., min_length=6, max_length=30)
    vehicle_type: str = Field(..., min_length=2, max_length=50)
    vehicle_number: str = Field(..., min_length=4, max_length=30)
    status: Literal["AVAILABLE", "BUSY", "OFFLINE"] = "AVAILABLE"
    current_zone_id: Optional[int] = None
    rating: float = Field(default=4.7, ge=1.0, le=5.0)
    email: Optional[str] = None
    password: Optional[str] = None


class DriverUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    phone: Optional[str] = Field(default=None, min_length=6, max_length=30)
    vehicle_type: Optional[str] = Field(default=None, min_length=2, max_length=50)
    vehicle_number: Optional[str] = Field(default=None, min_length=4, max_length=30)
    status: Optional[Literal["AVAILABLE", "BUSY", "OFFLINE"]] = None
    current_zone_id: Optional[int] = None
    rating: Optional[float] = Field(default=None, ge=1.0, le=5.0)


class DriverStatusUpdate(BaseModel):
    status: Literal["AVAILABLE", "BUSY", "OFFLINE"]


class DriverSelfStatusUpdate(BaseModel):
    status: Literal["AVAILABLE", "OFFLINE"]


class DriverOut(BaseModel):
    id: int
    driver_code: str
    name: str
    phone: str
    vehicle_type: str
    vehicle_number: str
    status: str
    current_zone_id: Optional[int] = None
    current_zone_name: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    is_simulated: bool
    rating: float
    active_allocation_status: Optional[str] = None
    active_allocation_zone: Optional[str] = None
    updated_at: datetime


class RideOut(BaseModel):
    id: int
    booking_id: str
    data_source: str
    ride_datetime: datetime
    ride_date: str
    ride_hour: int
    pickup_zone_id: Optional[int] = None
    pickup_location_name: str
    drop_location_name: str
    vehicle_type: str
    booking_status: str
    ride_distance: Optional[float] = None
    booking_value: Optional[float] = None
    driver_id: Optional[int] = None
    driver_code: Optional[str] = None
    driver_name: Optional[str] = None
    customer_id_ref: Optional[str] = None
    event_name: str
    driver_rating: Optional[float] = None
    customer_rating: Optional[float] = None
    payment_method: Optional[str] = None


class RideListResponse(BaseModel):
    items: list[RideOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class RideStatusUpdate(BaseModel):
    booking_status: Literal["Assigned", "In Progress", "Completed", "Cancelled by Driver"]


class PredictionGenerateRequest(BaseModel):
    target_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    target_hour: int = Field(..., ge=0, le=23)
    zone_id: Optional[int] = None  # If omitted, predicts for all 10 Pune zones
    ncr_tier: Optional[str] = None  # Optional direct NCR tier prediction
    event_type: str = "Normal Day"


class PredictionOut(BaseModel):
    id: int
    target_date: str
    target_hour: int
    zone_id: int
    zone_name: str
    context_type: str
    predicted_demand: float
    demand_level: str
    event_type: str
    model_version: str
    created_at: datetime


class AllocationRecommendRequest(BaseModel):
    target_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    target_hour: int = Field(..., ge=0, le=23)
    event_type: str = "Normal Day"


class AllocationDecisionRequest(BaseModel):
    driver_id: int
    zone_id: int
    prediction_id: Optional[int] = None
    recommended_drivers_needed: int = 1
    distance_km: Optional[float] = None
    reason: Optional[str] = None


class DriverAllocationActionRequest(BaseModel):
    decision: Literal["ACCEPT", "REJECT"]
    notes: Optional[str] = None


class NotificationOut(BaseModel):
    id: int
    user_id: int
    title: str
    message: str
    notification_type: str
    is_read: bool
    related_allocation_id: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}
