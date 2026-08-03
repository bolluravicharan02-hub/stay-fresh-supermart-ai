"""System and integration operational health endpoints."""
from fastapi import APIRouter
from app.integrations.health.service import IntegrationHealthService
router=APIRouter(prefix="/system", tags=["System"])
_health_service=IntegrationHealthService()
@router.get("/health", summary="Aggregate system health")
def system_health() -> dict[str, object]:
    """Return health for application, database, storage, and Google integrations."""
    return _health_service.system()
@router.get("/integrations", summary="Integration dependency health")
def integration_health() -> dict[str, object]:
    """Return storage, Document AI, and Google Sheets health only."""
    return {"integrations":[item.to_dict() for item in _health_service.integrations()]}
