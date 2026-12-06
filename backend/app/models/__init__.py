"""Export ORM entities for easy imports and metadata discovery."""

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

__all__ = [
    "User",
    "Zone",
    "Driver",
    "Ride",
    "DemandPrediction",
    "DriverAllocation",
    "AllocationHistory",
    "Notification",
]
