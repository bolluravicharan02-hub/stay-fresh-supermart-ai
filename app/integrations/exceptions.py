"""Integration-specific exceptions that avoid exposing provider secrets."""
from app.core.exceptions import AppException, IntegrationException
class ConfigurationError(AppException):
    """Raised for invalid or incomplete integration configuration."""
    status_code = 500
    error_code = "INTEGRATION_CONFIGURATION_ERROR"
class GoogleAuthenticationError(IntegrationException):
    """Raised when Google credential acquisition or validation fails."""
    error_code = "GOOGLE_AUTHENTICATION_ERROR"
class DocumentAIError(IntegrationException):
    """Raised for Document AI initialization or metadata failures."""
    error_code = "DOCUMENT_AI_ERROR"
class GoogleSheetsError(IntegrationException):
    """Raised for Google Sheets initialization or metadata failures."""
    error_code = "GOOGLE_SHEETS_ERROR"
class StorageError(AppException):
    """Raised for controlled local-storage failures."""
    status_code = 500
    error_code = "STORAGE_ERROR"
