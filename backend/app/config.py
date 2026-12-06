"""Application configuration loaded from .env with safe Windows path defaults."""

from pathlib import Path
import os
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = PROJECT_ROOT / ".env"
load_dotenv(dotenv_path=ENV_PATH)


def _resolve_sqlite_url(raw_url: str) -> str:
    """Resolve relative sqlite:///./... URLs against PROJECT_ROOT."""
    prefix = "sqlite:///./"
    if raw_url.startswith(prefix):
        rel_path = raw_url[len(prefix):]
        abs_path = (PROJECT_ROOT / rel_path).resolve()
        abs_path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{abs_path.as_posix()}"
    return raw_url


def _resolve_path(raw_path: str) -> Path:
    path = Path(raw_path)
    if not path.is_absolute():
        return (PROJECT_ROOT / path).resolve()
    return path


class Settings:
    APP_NAME: str = os.getenv(
        "APP_NAME", "AI Taxi Fleet Management and Demand Prediction System"
    )
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    DATABASE_URL: str = _resolve_sqlite_url(
        os.getenv("DATABASE_URL", "sqlite:///./database/taxi_fleet.db")
    )
    JWT_SECRET_KEY: str = os.getenv(
        "JWT_SECRET_KEY", "dev-taxi-fleet-secret-key-2026-pune-pilot"
    )
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "720")
    )
    CORS_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ]
    ML_DATASET_PATH: Path = _resolve_path(
        os.getenv("ML_DATASET_PATH", "ml/data/ncr_rides_final_event_dataset_2024.csv")
    )
    ML_MODEL_PATH: Path = _resolve_path(
        os.getenv("ML_MODEL_PATH", "ml/models/demand_rf_model.joblib")
    )
    ML_METADATA_PATH: Path = _resolve_path(
        os.getenv("ML_METADATA_PATH", "ml/models/model_metadata.json")
    )


settings = Settings()
