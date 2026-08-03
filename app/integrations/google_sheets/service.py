"""Lazy Google Sheets metadata service with bounded in-memory metadata cache."""
from __future__ import annotations
import time
from typing import Any
from googleapiclient.discovery import Resource, build
from loguru import logger
from app.core.config import Settings
from app.integrations.base.contracts import IntegrationHealth
from app.integrations.base.retry import retry_transient
from app.integrations.exceptions import ConfigurationError, GoogleSheetsError
from app.integrations.google.authentication import GoogleAuthenticationService
class GoogleSheetsService:
    """Reads spreadsheet metadata only; product import and matching are intentionally excluded."""
    _scope=["https://www.googleapis.com/auth/spreadsheets.readonly"]
    def __init__(self, settings: Settings, authentication: GoogleAuthenticationService | None = None, cache_ttl_seconds: int = 300) -> None:
        self._settings=settings; self._authentication=authentication or GoogleAuthenticationService(settings); self._client: Resource | None = None; self._cache: dict[str, Any] | None = None; self._cache_at=0.0; self._cache_ttl=cache_ttl_seconds
    def initialize(self) -> None:
        """Lazily build the Sheets API client after authentication succeeds."""
        if self._client is not None: return
        if not self._settings.google_sheet_id: raise ConfigurationError("GOOGLE_SHEET_ID is not configured.")
        try:
            credentials, _=self._authentication.initialize(self._scope)
            self._client=build("sheets", "v4", credentials=credentials, cache_discovery=False)
            logger.info("Google Sheets client initialized spreadsheet_id_configured=true")
        except ConfigurationError: raise
        except Exception as error: raise GoogleSheetsError("Unable to initialize Google Sheets client.") from error
    @retry_transient(attempts=3)
    def get_sheet_info(self) -> dict[str, Any]:
        """Return configured spreadsheet and worksheet metadata, using cache when valid."""
        if self._cache is not None and time.monotonic()-self._cache_at < self._cache_ttl: return self._cache
        self.initialize(); assert self._client is not None
        try:
            metadata=self._client.spreadsheets().get(spreadsheetId=self._settings.google_sheet_id, fields="spreadsheetId,properties.title,sheets(properties(sheetId,title,index))").execute()
            sheets=metadata.get("sheets", [])
            worksheet=next((item["properties"] for item in sheets if item["properties"].get("title")==self._settings.google_worksheet_name), None)
            if worksheet is None: raise GoogleSheetsError("Configured Google worksheet was not found.")
            self._cache={"spreadsheet_id":metadata.get("spreadsheetId"), "title":metadata.get("properties",{}).get("title"), "worksheet":worksheet}
            self._cache_at=time.monotonic(); return self._cache
        except GoogleSheetsError: raise
        except Exception as error: raise GoogleSheetsError("Unable to retrieve Google Sheets metadata.") from error
    def reload(self) -> dict[str, Any]:
        """Clear cached metadata and retrieve a fresh response."""
        self._cache=None; self._cache_at=0.0; return self.get_sheet_info()
    def health_check(self) -> IntegrationHealth:
        """Check configured spreadsheet and worksheet availability."""
        started=time.perf_counter()
        try:
            if not self._settings.google_sheet_id: return IntegrationHealth("google_sheets", "not_configured", 0.0, "GOOGLE_SHEET_ID is not configured.")
            return IntegrationHealth("google_sheets", "healthy", round((time.perf_counter()-started)*1000,2), details=self.get_sheet_info())
        except Exception as error:
            logger.warning("Google Sheets health check failed error_type={}", type(error).__name__)
            return IntegrationHealth("google_sheets", "unhealthy", round((time.perf_counter()-started)*1000,2), "Google Sheets connection validation failed.")
    def close(self) -> None:
        """Release cached references; Google discovery resources have no explicit close contract."""
        self._client=None; self._cache=None; self._cache_at=0.0
