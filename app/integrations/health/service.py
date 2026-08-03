"""Aggregate operational health checks for local and Google integrations."""
from __future__ import annotations
import time
from sqlalchemy import text
from app.db.session import engine
from app.integrations.base.contracts import IntegrationHealth
from app.integrations.factory import IntegrationFactory, integration_factory
class IntegrationHealthService:
    """Aggregates health outcomes without exposing credentials or vendor exception details."""
    def __init__(self, factory: IntegrationFactory = integration_factory) -> None: self._factory=factory
    def database_health(self) -> IntegrationHealth:
        """Verify the database accepts a minimal query."""
        started=time.perf_counter()
        try:
            with engine.connect() as connection: connection.execute(text("SELECT 1"))
            return IntegrationHealth("database", "healthy", round((time.perf_counter()-started)*1000,2))
        except Exception: return IntegrationHealth("database", "unhealthy", round((time.perf_counter()-started)*1000,2), "Database connectivity check failed.")
    def integrations(self) -> list[IntegrationHealth]:
        """Return dependency-specific checks, each isolated from failures in others."""
        return [self._factory.storage().health_check(), self._factory.document_ai().health_check(), self._factory.google_sheets().health_check()]
    def system(self) -> dict[str, object]:
        """Return application, database, storage, and cloud integration health."""
        checks=[self.database_health(), *self.integrations()]
        return {"application":{"name":"stay-fresh-ai-invoice-automation","status":"healthy"}, "checks":[item.to_dict() for item in checks]}
