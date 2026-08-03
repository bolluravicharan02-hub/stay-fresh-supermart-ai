"""Unit and endpoint tests for Stage 3 integration foundations."""
from __future__ import annotations
from pathlib import Path
from unittest.mock import MagicMock, patch
import pytest
from app.core.config import Settings
from app.integrations.base.retry import retry_transient
from app.integrations.exceptions import GoogleAuthenticationError, StorageError
from app.integrations.google.authentication import GoogleAuthenticationService
from app.integrations.storage.service import StorageService

def test_storage_save_checksum_delete_and_cleanup(tmp_path: Path) -> None:
    """Storage creates secure directories, validates content, and manages file lifecycle."""
    settings=Settings(upload_directory=tmp_path/"uploads", temp_directory=tmp_path/"temporary", allowed_extensions=[".pdf"], max_upload_size=100)
    storage=StorageService(settings)
    saved=storage.save(b"invoice", "supplier.pdf", content_type="application/pdf", temporary=True)
    assert saved.exists()
    assert storage.checksum(saved) == "52d6e3de4fa0dcc29946695f93940c3e7f26f30e1e39f4b1a49ad98839112786"
    assert storage.delete(saved) is True
    with pytest.raises(StorageError): storage.save(b"bad", "invoice.exe")
    with pytest.raises(StorageError): storage.save(b"x"*101, "invoice.pdf")

def test_credential_file_validation_rejects_missing_file(tmp_path: Path) -> None:
    """Authentication reports missing configured service-account files safely."""
    service=GoogleAuthenticationService(Settings(google_application_credentials=tmp_path/"missing.json"))
    with pytest.raises(GoogleAuthenticationError): service.validate_credential_file(tmp_path/"missing.json")

def test_google_authentication_uses_configured_service_account(tmp_path: Path) -> None:
    """Authentication accepts a private service-account path through the adapter."""
    credential_path=tmp_path/"service-account.json"; credential_path.write_text("{}")
    credential_path.chmod(0o600)
    mock_credentials=MagicMock(project_id="configured-project")
    with patch("app.integrations.google.authentication.service_account.Credentials.from_service_account_file", return_value=mock_credentials):
        service=GoogleAuthenticationService(Settings(google_application_credentials=credential_path, google_project_id="configured-project"))
        credentials, project_id=service.initialize(["scope"])
    assert credentials is mock_credentials
    assert project_id == "configured-project"

def test_retry_retries_transient_failure() -> None:
    """Retry helper retries a transient error and returns a later success."""
    attempts={"count":0}
    @retry_transient(attempts=3, base_delay_seconds=0, retryable=(RuntimeError,))
    def operation() -> str:
        attempts["count"] += 1
        if attempts["count"] < 3: raise RuntimeError("transient")
        return "ok"
    assert operation() == "ok"
    assert attempts["count"] == 3

def test_configuration_rejects_incomplete_document_ai_settings() -> None:
    """Document AI processor configuration requires an explicit project ID."""
    settings=Settings(document_ai_processor_id="processor")
    with pytest.raises(ValueError): settings.validate_integration_configuration()

def test_system_health_endpoints(client) -> None:
    """Health endpoints return application, database, storage, and cloud statuses."""
    response=client.get("/api/v1/system/health")
    assert response.status_code == 200
    payload=response.json()
    assert payload["application"]["status"] == "healthy"
    assert {item["name"] for item in payload["checks"]} == {"database", "local_storage", "google_document_ai", "google_sheets"}
    integrations=client.get("/api/v1/system/integrations")
    assert integrations.status_code == 200
    assert len(integrations.json()["integrations"]) == 3
