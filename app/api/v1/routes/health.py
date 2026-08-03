"""Health and version endpoints for operational checks."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from app.core.config import Settings, get_settings
from app.core.constants import HEALTH_STATUS_OK, SERVICE_NAME

router = APIRouter(tags=["System"])


class HealthResponse(BaseModel):
    """Response schema for the liveness health endpoint."""

    model_config = ConfigDict(extra="forbid")

    status: str
    service: str
    timestamp: datetime


class VersionResponse(BaseModel):
    """Response schema for application version information."""

    model_config = ConfigDict(extra="forbid")

    service: str
    version: str
    environment: str


@router.get("/health", response_model=HealthResponse, summary="Liveness health check")
def health_check() -> HealthResponse:
    """Return a liveness response without invoking external dependencies."""
    return HealthResponse(status=HEALTH_STATUS_OK, service=SERVICE_NAME, timestamp=datetime.now(UTC))


@router.get("/version", response_model=VersionResponse, summary="Application version")
def version(settings: Settings = Depends(get_settings)) -> VersionResponse:
    """Return deployed application version and runtime environment."""
    return VersionResponse(
        service=SERVICE_NAME,
        version=settings.app_version,
        environment=settings.app_env.value,
    )
