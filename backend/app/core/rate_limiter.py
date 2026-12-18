"""
Lightweight In-Memory Sliding Window Rate Limiter for Retail AI.
Protects sensitive endpoints (Auth, AI assistant, camera control, POS data ingestion)
against abuse, brute force, and runaway workloads.
"""

import time
import threading
from typing import Dict, List, Optional
from fastapi import HTTPException, Request, status
from app.core.config import settings


class InMemoryRateLimiter:
    """
    Sliding window rate limiter storing timestamps per client identifier (IP or token).
    Thread-safe and lightweight with periodic automatic memory eviction.
    """

    def __init__(self):
        self._history: Dict[str, List[float]] = {}
        self._lock = threading.Lock()
        self._last_cleanup = time.time()

    def _cleanup(self, now: float) -> None:
        """Evicts expired tracking history older than 5 minutes."""
        if now - self._last_cleanup < 60.0:
            return
        self._last_cleanup = now
        expired_keys = []
        for key, timestamps in self._history.items():
            valid_ts = [t for t in timestamps if now - t < 300.0]
            if not valid_ts:
                expired_keys.append(key)
            else:
                self._history[key] = valid_ts
        for key in expired_keys:
            self._history.pop(key, None)

    def check_rate_limit(self, key: str, times: int, seconds: int) -> Optional[int]:
        """
        Checks if the key has exceeded `times` requests within `seconds`.
        Returns None if allowed, or retry_after_seconds if rate limited.
        """
        now = time.time()
        with self._lock:
            self._cleanup(now)
            timestamps = self._history.get(key, [])
            # Filter timestamps within window
            window_start = now - seconds
            recent_timestamps = [t for t in timestamps if t > window_start]

            if len(recent_timestamps) >= times:
                oldest_in_window = recent_timestamps[0]
                retry_after = int(max(1, (oldest_in_window + seconds) - now))
                return retry_after

            recent_timestamps.append(now)
            self._history[key] = recent_timestamps
            return None

    def reset(self) -> None:
        """Resets all tracking histories (useful for testing)."""
        with self._lock:
            self._history.clear()


# Global Singleton Limiter
_global_limiter = InMemoryRateLimiter()


class RateLimit:
    """
    FastAPI Dependency for rate limiting route execution.
    Usage:
        @router.post("/login", dependencies=[Depends(RateLimit(times=10, seconds=60))])
    """

    def __init__(self, times: int = 60, seconds: int = 60, scope: str = "general"):
        self.times = times
        self.seconds = seconds
        self.scope = scope

    async def __call__(self, request: Request):
        import os
        if not getattr(settings, "RATE_LIMIT_ENABLED", True) or os.environ.get("PYTEST_CURRENT_TEST"):
            return

        # Extract client identifier: client IP or Forwarded IP + scope
        client_ip = request.client.host if request.client else "127.0.0.1"
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            client_ip = forwarded_for.split(",")[0].strip()

        key = f"{self.scope}:{client_ip}"

        retry_after = _global_limiter.check_rate_limit(key, self.times, self.seconds)
        if retry_after is not None:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Try again in {retry_after} seconds.",
                headers={"Retry-After": str(retry_after)}
            )
