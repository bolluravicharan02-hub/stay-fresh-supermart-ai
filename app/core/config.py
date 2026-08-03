"""Typed application configuration and environment validation."""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    """Supported runtime environments."""

    DEVELOPMENT = "development"
    TESTING = "testing"
    PRODUCTION = "production"


class Settings(BaseSettings):
    """Application settings loaded from environment variables and `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env: Environment = Environment.DEVELOPMENT
    app_name: str = "Stay Fresh Super Mart AI Invoice Automation System"
    app_version: str = "0.1.0"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    secret_key: SecretStr = Field(
        default=SecretStr("development-only-secret-change-before-production"),
        min_length=32,
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=30, gt=0)

    database_url: str = "sqlite:///./stay_fresh.db"
    database_echo: bool = False

    allowed_hosts: list[str] = Field(default_factory=lambda: ["localhost", "127.0.0.1", "testserver"])
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])
    cors_allow_credentials: bool = True
    request_id_header: str = "X-Request-ID"
    correlation_id_header: str = "X-Correlation-ID"

    log_level: str = "INFO"
    log_dir: Path = Path("logs")
    log_rotation: str = "10 MB"
    log_retention: str = "14 days"
    json_logs: bool = False

    upload_dir: Path = Path("uploads")
    credentials_dir: Path = Path("credentials")

    google_application_credentials: Path | None = None
    google_project_id: str | None = None
    document_ai_location: str = "us"
    document_ai_processor_id: str | None = None
    google_sheet_id: str | None = None
    google_worksheet_name: str = "Products"
    upload_directory: Path = Path("uploads")
    temp_directory: Path = Path("uploads/temporary")
    max_upload_size: int = Field(default=25 * 1024 * 1024, gt=0)
    allowed_extensions: list[str] = Field(
        default_factory=lambda: [".pdf", ".png", ".jpg", ".jpeg", ".webp"]
    )

    @field_validator("allowed_hosts", "cors_origins", "allowed_extensions", mode="before")
    @classmethod
    def parse_csv_list(cls, value: str | list[str]) -> list[str]:
        """Convert comma-separated environment values to cleaned lists."""
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, value: str) -> str:
        """Validate and normalize the configured log level."""
        normalized = value.upper()
        allowed = {"TRACE", "DEBUG", "INFO", "SUCCESS", "WARNING", "ERROR", "CRITICAL"}
        if normalized not in allowed:
            raise ValueError(f"LOG_LEVEL must be one of: {', '.join(sorted(allowed))}")
        return normalized

    @model_validator(mode="after")
    def validate_environment(self) -> Settings:
        """Enforce safety requirements that are specific to production."""
        if self.app_env is Environment.PRODUCTION:
            if self.debug:
                raise ValueError("DEBUG must be false in production")
            if self.database_url.startswith("sqlite"):
                raise ValueError("DATABASE_URL must use PostgreSQL in production")
            insecure_values = {
                "development-only-secret-change-before-production",
                "change-me-to-a-long-random-secret-at-least-32-characters",
            }
            if self.secret_key.get_secret_value() in insecure_values:
                raise ValueError("SECRET_KEY must be changed in production")
            if "*" in self.allowed_hosts:
                raise ValueError("ALLOWED_HOSTS must not contain '*' in production")
        return self

    def validate_integration_configuration(self) -> None:
        """Validate configured integration combinations without requiring optional services."""
        if self.document_ai_processor_id and not self.google_project_id:
            raise ValueError("GOOGLE_PROJECT_ID is required when DOCUMENT_AI_PROCESSOR_ID is set")
        if self.google_application_credentials and not self.google_application_credentials.is_file():
            raise ValueError("GOOGLE_APPLICATION_CREDENTIALS must reference an existing file")
        if not self.document_ai_location.strip():
            raise ValueError("DOCUMENT_AI_LOCATION cannot be empty")
        if any(not extension.startswith(".") for extension in self.allowed_extensions):
            raise ValueError("ALLOWED_EXTENSIONS entries must start with a dot")

    def ensure_runtime_directories(self) -> None:
        """Create local runtime directories when they do not already exist."""
        for directory in (self.log_dir, self.upload_dir, self.credentials_dir, self.upload_directory, self.temp_directory):
            directory.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    """Return the cached, validated application settings instance."""
    return Settings()
