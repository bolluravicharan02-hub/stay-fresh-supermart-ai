"""Common integration contracts and health-response types."""
from __future__ import annotations
from dataclasses import asdict, dataclass
from typing import Any, Protocol

@dataclass(frozen=True, slots=True)
class IntegrationHealth:
    """A dependency health outcome safe to expose through operational APIs."""
    name: str
    status: str
    response_time_ms: float
    message: str | None = None
    details: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize health information into JSON-compatible primitives."""
        return asdict(self)

class ManagedIntegration(Protocol):
    """Minimal lifecycle contract for factory-managed services."""
    def initialize(self) -> None: ...
    def health_check(self) -> IntegrationHealth: ...
    def close(self) -> None: ...
