import asyncio
import time
from collections import deque
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    retry_after_seconds: int = 0


# Async in-memory sliding-window rate limiter per user
class GeminiRateLimiter:
    def __init__(self, max_requests: int = 10, window_seconds: int = 60, clock: Callable[[], float] = time.monotonic) -> None:
        if max_requests <= 0:
            raise ValueError("max_requests must be greater than zero.")

        if window_seconds <= 0:
            raise ValueError("window_seconds must be greater than zero.")

        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._clock = clock
        self._requests: dict[int, deque[float]] = {}    # Store per-user request timestamps in a deque for eviction from the left
        self._lock = asyncio.Lock()     # Serialize access across concurrent coroutines on the same event loop

    async def acquire(self, user_id: int) -> RateLimitResult:
        # Sample time outside the lock to keep the critical section short
        now = self._clock()

        async with self._lock:
            user_requests = self._requests.get(user_id)

            # Lazily allocate a deque only when the user actually makes a request
            if user_requests is None:
                user_requests = deque()
                self._requests[user_id] = user_requests

            cutoff = now - self._window_seconds

            # Evict timestamps that fell outside the sliding window
            while user_requests and user_requests[0] <= cutoff:
                user_requests.popleft()

            # Reject when the quota is full and compute a ceilinged retry delay
            if len(user_requests) >= self._max_requests:
                retry_after = max(
                    1,
                    int(user_requests[0] + self._window_seconds - now + 0.999),
                )

                return RateLimitResult(
                    allowed=False,
                    retry_after_seconds=retry_after,
                )

            # Record the accepted request timestamp
            user_requests.append(now)

            return RateLimitResult(allowed=True)

    # Remove users whose requests have all expired
    async def cleanup(self) -> None:
        now = self._clock()
        cutoff = now - self._window_seconds

        async with self._lock:
            expired_users = []

            # Prune expired timestamps first so partially stale users can also be evicted
            for user_id, user_requests in self._requests.items():
                while user_requests and user_requests[0] <= cutoff:
                    user_requests.popleft()

                if not user_requests:
                    expired_users.append(user_id)

            # Delete keys outside the iteration loop to avoid RuntimeError
            for user_id in expired_users:
                del self._requests[user_id]
