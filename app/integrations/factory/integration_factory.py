"""Thread-safe lazy singleton factory for infrastructure integration services."""
from __future__ import annotations
from threading import RLock
from app.core.config import Settings, get_settings
from app.integrations.document_ai.service import DocumentAIService
from app.integrations.google.authentication import GoogleAuthenticationService
from app.integrations.google_sheets.service import GoogleSheetsService
from app.integrations.storage.service import StorageService
class IntegrationFactory:
    """Owns lazily initialized application-wide integration service singletons."""
    def __init__(self, settings: Settings | None = None) -> None:
        self._settings=settings or get_settings(); self._lock=RLock(); self._authentication: GoogleAuthenticationService | None=None; self._document_ai: DocumentAIService | None=None; self._sheets: GoogleSheetsService | None=None; self._storage: StorageService | None=None
    def authentication(self) -> GoogleAuthenticationService:
        """Return the singleton Google authentication service."""
        with self._lock:
            if self._authentication is None: self._authentication=GoogleAuthenticationService(self._settings)
            return self._authentication
    def document_ai(self) -> DocumentAIService:
        """Return the singleton Document AI service without forcing client creation."""
        with self._lock:
            if self._document_ai is None: self._document_ai=DocumentAIService(self._settings, self.authentication())
            return self._document_ai
    def google_sheets(self) -> GoogleSheetsService:
        """Return the singleton Google Sheets service without forcing API access."""
        with self._lock:
            if self._sheets is None: self._sheets=GoogleSheetsService(self._settings, self.authentication())
            return self._sheets
    def storage(self) -> StorageService:
        """Return the singleton local storage service."""
        with self._lock:
            if self._storage is None: self._storage=StorageService(self._settings)
            return self._storage
    def close_all(self) -> None:
        """Release all already-created service resources; safe to call repeatedly."""
        with self._lock:
            for service in (self._document_ai, self._sheets, self._storage, self._authentication):
                if service is not None: service.close()
            self._document_ai=None; self._sheets=None; self._storage=None; self._authentication=None
integration_factory=IntegrationFactory()
