"""FastAPI application entry point."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.config import settings
from backend.app.routes.allocations import router as allocations_router
from backend.app.routes.auth import router as auth_router
from backend.app.routes.dashboard import router as dashboard_router
from backend.app.routes.drivers import router as drivers_router
from backend.app.routes.hotspots import router as hotspots_router
from backend.app.routes.notifications import router as notifications_router
from backend.app.routes.predictions import router as predictions_router
from backend.app.routes.rides import router as rides_router
from backend.app.seed import init_and_seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite schema and idempotent seed data on startup."""
    init_and_seed_database(include_ncr_csv=True)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="AI-powered Taxi Fleet Management, Demand Prediction, Hotspot Mapping, and Driver Allocation API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(drivers_router)
app.include_router(rides_router)
app.include_router(predictions_router)
app.include_router(hotspots_router)
app.include_router(allocations_router)
app.include_router(notifications_router)


@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
    }
