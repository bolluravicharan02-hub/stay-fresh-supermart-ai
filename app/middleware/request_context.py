"""Request context, timing, and structured request logging middleware."""

from __future__ import annotations

import time
from uuid import uuid4

from fastapi import Request
from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.core.config import Settings
from app.core.logging import bind_request_context, clear_request_context


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Assign request IDs, measure duration, and log every HTTP request."""

    def __init__(self, app: object, settings: Settings) -> None:
        """Initialize middleware with validated application settings."""
        super().__init__(app)
        self.settings = settings

    async def dispatch(self, request: Request, call_next: object) -> Response:
        """Process a request and emit timing and correlation information."""
        request_id = request.headers.get(self.settings.request_id_header) or str(uuid4())
        correlation_id = request.headers.get(self.settings.correlation_id_header) or request_id
        request.state.request_id = request_id
        request.state.correlation_id = correlation_id
        tokens = bind_request_context(request_id, correlation_id)
        started_at = time.perf_counter()
        try:
            response = await call_next(request)  # type: ignore[misc]
        except Exception:
            duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
            logger.exception(
                "HTTP request failed method={} path={} duration_ms={}",
                request.method,
                request.url.path,
                duration_ms,
            )
            raise
        else:
            duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
            response.headers[self.settings.request_id_header] = request_id
            response.headers[self.settings.correlation_id_header] = correlation_id
            response.headers["X-Process-Time-Ms"] = str(duration_ms)
            logger.info(
                "HTTP request completed method={} path={} status_code={} duration_ms={}",
                request.method,
                request.url.path,
                response.status_code,
                duration_ms,
            )
            return response
        finally:
            clear_request_context(tokens)
