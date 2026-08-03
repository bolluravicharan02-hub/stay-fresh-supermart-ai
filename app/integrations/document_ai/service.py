"""Lazy, observable Google Document AI metadata integration; no OCR processing."""
from __future__ import annotations
import time
from typing import Any
from google.api_core.client_options import ClientOptions
from google.api_core.exceptions import GoogleAPICallError, RetryError, ServiceUnavailable
from google.cloud import documentai
from google.protobuf.json_format import MessageToDict
from pathlib import Path
from loguru import logger
from app.core.config import Settings
from app.integrations.base.contracts import IntegrationHealth
from app.integrations.base.retry import retry_transient
from app.integrations.exceptions import ConfigurationError, DocumentAIError, GoogleAuthenticationError
from app.integrations.google.authentication import GoogleAuthenticationService
class DocumentAIService:
    """Manages Document AI client lifecycle and validates processor availability."""
    _scope=["https://www.googleapis.com/auth/cloud-platform"]
    def __init__(self, settings: Settings, authentication: GoogleAuthenticationService | None = None) -> None:
        self._settings=settings; self._authentication=authentication or GoogleAuthenticationService(settings); self._client: documentai.DocumentProcessorServiceClient | None = None; self._project_id: str | None = None
    def validate_credentials(self) -> bool:
        """Validate credentials and configured processor prerequisites without processing a document."""
        if not self._settings.document_ai_processor_id: raise ConfigurationError("DOCUMENT_AI_PROCESSOR_ID is not configured.")
        self._authentication.initialize(self._scope); return True
    def initialize(self) -> None:
        """Lazily initialize a regional Document AI client."""
        if self._client is not None: return
        self.validate_credentials()
        try:
            credentials, project_id=self._authentication.initialize(self._scope)
            endpoint=f"{self._settings.document_ai_location}-documentai.googleapis.com"
            self._client=documentai.DocumentProcessorServiceClient(credentials=credentials, client_options=ClientOptions(api_endpoint=endpoint))
            self._project_id=project_id
            logger.info("Document AI client initialized location={} processor_id={}", self._settings.document_ai_location, self._settings.document_ai_processor_id)
        except (ConfigurationError, GoogleAuthenticationError): raise
        except Exception as error: raise DocumentAIError("Unable to initialize Document AI client.") from error
    @retry_transient(attempts=3, retryable=(GoogleAPICallError, RetryError, ServiceUnavailable))
    def get_processor_info(self) -> dict[str, Any]:
        """Retrieve processor metadata as a connectivity and authorization validation."""
        self.initialize()
        assert self._client is not None and self._project_id is not None
        name=self._client.processor_path(self._project_id, self._settings.document_ai_location, self._settings.document_ai_processor_id or "")
        try:
            processor=self._client.get_processor(name=name)
            return {"name":processor.name,"display_name":processor.display_name,"type":processor.type_,"state":str(processor.state)}
        except Exception as error: raise DocumentAIError("Unable to retrieve Document AI processor metadata.") from error
    @retry_transient(attempts=3, retryable=(GoogleAPICallError, RetryError, ServiceUnavailable, DocumentAIError))
    def process_document(self, file_path: Path, mime_type: str, timeout_seconds: float = 20.0) -> dict[str, Any]:
        """Submit one validated stored invoice to Document AI and return raw response data."""
        if not file_path.is_file(): raise DocumentAIError("Uploaded invoice file is unavailable.")
        if mime_type not in {"application/pdf", "image/png", "image/jpeg", "image/webp"}: raise DocumentAIError("Unsupported Document AI MIME type.")
        self.initialize(); assert self._client is not None and self._project_id is not None
        started=time.perf_counter()
        name=self._client.processor_path(self._project_id, self._settings.document_ai_location, self._settings.document_ai_processor_id or "")
        try:
            response=self._client.process_document(request=documentai.ProcessRequest(name=name, raw_document=documentai.RawDocument(content=file_path.read_bytes(), mime_type=mime_type)), timeout=timeout_seconds)
            latency=round((time.perf_counter()-started)*1000,2)
            raw=MessageToDict(response.document._pb, preserving_proto_field_name=True)
            logger.info("Document AI completed latency_ms={} filename={}", latency, file_path.name)
            return {"document":response.document,"raw_response":raw,"raw_text":response.document.text,"latency_ms":latency}
        except Exception as error:
            logger.warning("Document AI processing failed error_type={} filename={}", type(error).__name__, file_path.name)
            raise DocumentAIError("Document AI processing failed.") from error

    def health_check(self) -> IntegrationHealth:
        """Perform a lightweight processor metadata health check."""
        started=time.perf_counter()
        try:
            if not self._settings.document_ai_processor_id: return IntegrationHealth("google_document_ai", "not_configured", 0.0, "DOCUMENT_AI_PROCESSOR_ID is not configured.")
            details=self.get_processor_info()
            return IntegrationHealth("google_document_ai", "healthy", round((time.perf_counter()-started)*1000,2), details=details)
        except Exception as error:
            logger.warning("Document AI health check failed error_type={}", type(error).__name__)
            return IntegrationHealth("google_document_ai", "unhealthy", round((time.perf_counter()-started)*1000,2), "Document AI connection validation failed.")
    def close(self) -> None:
        """Close the underlying transport when supported and discard references."""
        if self._client is not None:
            transport=getattr(self._client, "transport", None)
            close=getattr(transport, "close", None)
            if callable(close): close()
        self._client=None; self._project_id=None
