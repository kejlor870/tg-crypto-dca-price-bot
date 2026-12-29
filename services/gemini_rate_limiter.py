
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Callable

# How it works with default settings:
# - A single user can make a maximum of 10 requests within 60 seconds.
# - Any subsequent request will be rejected until space becomes available within the time window.
# - The result includes the time after which it is worth trying again.
# - Each user has their own individual limit.
# - A lock protects counter operations during concurrent calls.


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    retry_after_seconds: int = 0


# In-memory sliding-window rate limiter per user.
class GeminiRateLimiter:
    def __init__(self, max_requests: int = 10, window_seconds: int = 60, clock: Callable[[], float] = time.monotonic) -> None:
        if max_requests <= 0:
            raise ValueError("max_requests must be greater than zero.")

        if window_seconds <= 0:
            raise ValueError("window_seconds must be greater than zero.")

        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._clock = clock
        self._requests: dict[int, deque[float]] = defaultdict(deque)    # Store per-user timestamps in a deque for eviction from the front
        self._lock = threading.Lock()   # Guard all reads and writes to per-user deques across threads

    def acquire(self, user_id: int) -> RateLimitResult:
        now = self._clock()

        with self._lock:
            user_requests = self._requests[user_id]
            cutoff = now - self._window_seconds

            # Drop timestamps outside the active sliding window
            while user_requests and user_requests[0] <= cutoff:
                user_requests.popleft()

            # Reject if the user has already reached the quota inside the window
            if len(user_requests) >= self._max_requests:
                # Ceil the remaining wait time so clients do not retry too early
                retry_after = max(
                    1,
                    int(user_requests[0] + self._window_seconds - now + 0.999),
                )
                return RateLimitResult(
                    allowed=False,
                    retry_after_seconds=retry_after,
                )

            user_requests.append(now)

            return RateLimitResult(allowed=True)
