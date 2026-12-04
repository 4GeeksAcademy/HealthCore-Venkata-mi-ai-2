"""Per-staff window for routes that call a language model.

Unset environment values use the defaults. An unreadable value is logged by
setting name and also falls back, so a bad deploy setting does not take the
route down.
"""

from __future__ import annotations

import logging
import os
import time
from threading import Lock

from fastapi import HTTPException, status

logger = logging.getLogger(__name__)

DEFAULT_LIMIT = 30
DEFAULT_WINDOW_SECONDS = 60
RATE_LIMIT_DETAIL = (
    "The assistant is receiving too many questions. Please wait a minute and try again."
)
UNAVAILABLE_DETAIL = "The knowledge assistant is temporarily unavailable. Please try again."

_env_cache: dict[str, tuple[str, int]] = {}


def _positive_int(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    cached = _env_cache.get(name)
    if cached is not None and cached[0] == raw:
        return cached[1]
    value = default
    if raw:
        try:
            parsed = int(raw)
        except ValueError:
            parsed = 0
        if parsed >= 1:
            value = parsed
        else:
            logger.warning("Unreadable %s; using default", name)
    _env_cache[name] = (raw, value)
    return value


class ModelRateLimiter:
    def __init__(self) -> None:
        self._lock = Lock()
        self._hits: dict[str, list[float]] = {}
        self.limit = DEFAULT_LIMIT
        self.window_seconds = DEFAULT_WINDOW_SECONDS

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()
        _env_cache.clear()

    def allow(self, user_id: str) -> None:
        limit = _positive_int("AGENT_MODEL_RATE_LIMIT", DEFAULT_LIMIT)
        window = _positive_int("AGENT_MODEL_RATE_WINDOW_SECONDS", DEFAULT_WINDOW_SECONDS)
        self.limit = limit
        self.window_seconds = window
        now = time.monotonic()
        key = user_id or "staff"
        with self._lock:
            recent = [stamp for stamp in self._hits.get(key, []) if now - stamp < window]
            if len(recent) >= limit:
                self._hits[key] = recent
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=RATE_LIMIT_DETAIL,
                    headers={"Retry-After": str(window)},
                )
            recent.append(now)
            self._hits[key] = recent


model_rate_limiter = ModelRateLimiter()


def enforce_model_rate_limit(user: dict) -> None:
    """Raise 429 before a model call. Any other failure becomes a 503 sentence."""
    try:
        model_rate_limiter.allow(str(user.get("id") or "staff"))
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Model rate limit failed (%s)", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=UNAVAILABLE_DETAIL,
        ) from exc
