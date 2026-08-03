"""Domain exceptions and centralized FastAPI exception handlers."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from loguru import logger
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError


class AppException(Exception):
    """Base exception for expected application failures."""

    status_code = status.HTTP_400_BAD_REQUEST
    error_code = "APPLICATION_ERROR"

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        """Initialize an application exception."""
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ValidationException(AppException):
    """Raised when application-level validation fails."""

    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    error_code = "VALIDATION_ERROR"


class DatabaseException(AppException):
    """Raised when database access fails."""

    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    error_code = "DATABASE_ERROR"


class IntegrationException(AppException):
    """Raised when an external service integration fails."""

    status_code = status.HTTP_502_BAD_GATEWAY
    error_code = "INTEGRATION_ERROR"


class AuthenticationException(AppException):
    """Raised when authentication is required or invalid."""

    status_code = status.HTTP_401_UNAUTHORIZED
    error_code = "AUTHENTICATION_ERROR"


class NotFoundException(AppException):
    """Raised when a requested resource does not exist."""

    status_code = status.HTTP_404_NOT_FOUND
    error_code = "NOT_FOUND"


class OCRException(IntegrationException):
    """Reserved for future OCR processing failures."""

    error_code = "OCR_ERROR"


class AutomationException(IntegrationException):
    """Reserved for future automation processing failures."""

    error_code = "AUTOMATION_ERROR"


def _error_response(
    request: Request,
    status_code: int,
    error_code: str,
    message: str,
    details: Any = None,
) -> JSONResponse:
    """Create the standard API error response envelope."""
    body: dict[str, Any] = {
        "error": {
            "code": error_code,
            "message": message,
            "request_id": getattr(request.state, "request_id", None),
            "correlation_id": getattr(request.state, "correlation_id", None),
        }
    }
    if details is not None:
        body["error"]["details"] = details
    return JSONResponse(status_code=status_code, content=body)


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers on the supplied application."""

    @app.exception_handler(AppException)
    async def handle_app_exception(request: Request, exc: AppException) -> JSONResponse:
        logger.warning("Application exception: {}", exc.message)
        headers = {"WWW-Authenticate": "Bearer"} if isinstance(exc, AuthenticationException) else None
        response = _error_response(request, exc.status_code, exc.error_code, exc.message, exc.details)
        if headers:
            response.headers.update(headers)
        return response

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        logger.warning("Request validation failed")
        return _error_response(
            request,
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "REQUEST_VALIDATION_ERROR",
            "Request validation failed.",
            exc.errors(),
        )

    @app.exception_handler(ValidationError)
    async def handle_validation_error(request: Request, exc: ValidationError) -> JSONResponse:
        logger.warning("Pydantic validation failed")
        return _error_response(
            request,
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "VALIDATION_ERROR",
            "Validation failed.",
            exc.errors(),
        )

    @app.exception_handler(SQLAlchemyError)
    async def handle_database_error(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        logger.exception("Database operation failed")
        return _error_response(
            request,
            DatabaseException.status_code,
            DatabaseException.error_code,
            "A database operation failed.",
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled application exception")
        return _error_response(
            request,
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "INTERNAL_SERVER_ERROR",
            "An unexpected internal error occurred.",
        )
