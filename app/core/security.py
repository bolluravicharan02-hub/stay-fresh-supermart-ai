"""Security primitives prepared for future authentication implementation."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from passlib.context import CryptContext

from app.core.config import Settings

_password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Return a bcrypt hash for a plaintext password."""
    return _password_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Return whether a plaintext password matches its stored hash."""
    return _password_context.verify(plain_password, hashed_password)


def build_jwt_claims(subject: str, settings: Settings, extra_claims: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build JWT claims without signing a token; signing is deferred to the auth module."""
    expires_at = datetime.now(UTC) + timedelta(minutes=settings.access_token_expire_minutes)
    claims: dict[str, Any] = {"sub": subject, "exp": expires_at, "alg": settings.jwt_algorithm}
    if extra_claims:
        claims.update(extra_claims)
    return claims
