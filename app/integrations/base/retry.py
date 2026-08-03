"""Small dependency-free retry utility for transient integration failures."""
from __future__ import annotations
import time
from collections.abc import Callable
from typing import ParamSpec, TypeVar
from loguru import logger
P = ParamSpec("P")
T = TypeVar("T")
def retry_transient(*, attempts: int = 3, base_delay_seconds: float = 0.25, retryable: tuple[type[Exception], ...] = (Exception,)) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """Retry configured transient exception types with bounded exponential delay."""
    def decorator(function: Callable[P, T]) -> Callable[P, T]:
        def wrapped(*args: P.args, **kwargs: P.kwargs) -> T:
            for attempt in range(1, attempts + 1):
                try: return function(*args, **kwargs)
                except retryable as error:
                    if attempt == attempts: raise
                    delay = base_delay_seconds * (2 ** (attempt - 1))
                    logger.warning("Integration retry function={} attempt={}/{} delay_seconds={} error={}", function.__qualname__, attempt, attempts, delay, type(error).__name__)
                    time.sleep(delay)
            raise RuntimeError("Retry loop ended unexpectedly")
        return wrapped
    return decorator
