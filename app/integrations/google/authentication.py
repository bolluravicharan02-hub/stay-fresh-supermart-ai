"""Google Application Default Credentials acquisition and file validation."""
from __future__ import annotations
import os
import stat
from pathlib import Path
from typing import Any
from google.auth import default
from google.auth.credentials import Credentials
from google.oauth2 import service_account
from loguru import logger
from app.core.config import Settings
from app.integrations.exceptions import GoogleAuthenticationError
class GoogleAuthenticationService:
    """Creates scoped Google credentials from a service account or workload identity."""
    def __init__(self, settings: Settings) -> None:
        self._settings=settings
        self._credentials: Credentials | None = None
        self._project_id: str | None = None
    def validate_credential_file(self, path: Path) -> None:
        """Validate that a configured credential file is a regular non-world-readable file."""
        if not path.is_file(): raise GoogleAuthenticationError("Configured Google credential file does not exist.")
        if os.name != "nt" and path.stat().st_mode & (stat.S_IRWXG | stat.S_IRWXO):
            raise GoogleAuthenticationError("Google credential file permissions are too permissive; use owner-only access.")
    def initialize(self, scopes: list[str]) -> tuple[Credentials, str]:
        """Lazily load and cache scoped credentials, supporting ADC in production."""
        if self._credentials is not None and self._project_id is not None: return self._credentials, self._project_id
        try:
            credential_path=self._settings.google_application_credentials
            if credential_path:
                self.validate_credential_file(credential_path)
                credentials=service_account.Credentials.from_service_account_file(str(credential_path), scopes=scopes)
                project_id=self._settings.google_project_id or credentials.project_id
            else:
                credentials, discovered_project=default(scopes=scopes)
                project_id=self._settings.google_project_id or discovered_project
            if not project_id: raise GoogleAuthenticationError("GOOGLE_PROJECT_ID is required when it cannot be discovered from credentials.")
            self._credentials=credentials; self._project_id=project_id
            logger.info("Google credentials initialized authentication_mode={} project_id={}", "service_account_file" if credential_path else "application_default_credentials", project_id)
            return credentials, project_id
        except GoogleAuthenticationError: raise
        except Exception as error:
            logger.warning("Google credential initialization failed error_type={}", type(error).__name__)
            raise GoogleAuthenticationError("Unable to initialize Google credentials.") from error
    def close(self) -> None:
        """Discard cached credential references without logging sensitive details."""
        self._credentials=None; self._project_id=None
