"""Structured application logging built on Loguru."""

from __future__ import annotations

import sys
from contextvars import ContextVar
from typing import Any

from loguru import logger

from app.core.config import Settings

request_id_context: ContextVar[str | None] = ContextVar("request_id", default=None)
correlation_id_context: ContextVar[str | None] = ContextVar("correlation_id", default=None)


def _patch_record(record: dict[str, Any]) -> None:
    """Attach request-scoped identifiers to every log record."""
    record["extra"].setdefault("request_id", request_id_context.get())
    record["extra"].setdefault("correlation_id", correlation_id_context.get())


def configure_logging(settings: Settings) -> None:
    """Configure console, rotating application, and separate error log sinks."""
    settings.log_dir.mkdir(parents=True, exist_ok=True)
    logger.remove()
    logger.configure(patcher=_patch_record)

    console_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
        "<level>{level: <8}</level> | "
        "request_id={extra[request_id]} correlation_id={extra[correlation_id]} | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    )
    logger.add(
        sys.stdout,
        level=settings.log_level,
        format=console_format,
        serialize=settings.json_logs,
        enqueue=True,
        backtrace=settings.debug,
        diagnose=settings.debug,
    )
    logger.add(
        settings.log_dir / "application.log",
        level=settings.log_level,
        rotation=settings.log_rotation,
        retention=settings.log_retention,
        serialize=True,
        enqueue=True,
        backtrace=False,
        diagnose=False,
    )
    logger.add(
        settings.log_dir / "error.log",
        level="ERROR",
        rotation=settings.log_rotation,
        retention=settings.log_retention,
        serialize=True,
        enqueue=True,
        backtrace=False,
        diagnose=False,
    )


def bind_request_context(request_id: str, correlation_id: str) -> tuple[Any, Any]:
    """Set request identifiers and return tokens needed to reset the context."""
    return (
        request_id_context.set(request_id),
        correlation_id_context.set(correlation_id),
    )


def clear_request_context(tokens: tuple[Any, Any]) -> None:
    """Reset request-scoped logging identifiers after a request completes."""
    request_id_context.reset(tokens[0])
    correlation_id_context.reset(tokens[1])
