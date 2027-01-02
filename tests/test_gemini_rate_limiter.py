import asyncio
import unittest

from services.gemini_rate_limiter import GeminiRateLimiter


class TestGeminiRateLimiter(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.now = 1000.0
        self.limiter = GeminiRateLimiter(
            max_requests=2,
            window_seconds=60,
            clock=lambda: self.now,
        )

    async def test_allows_requests_within_limit(self):
        self.assertTrue((await self.limiter.acquire(123)).allowed)
        self.assertTrue((await self.limiter.acquire(123)).allowed)

    async def test_blocks_request_over_limit(self):
        await self.limiter.acquire(123)
        await self.limiter.acquire(123)

        result = await self.limiter.acquire(123)

        self.assertFalse(result.allowed)
        self.assertEqual(result.retry_after_seconds, 60)

    async def test_allows_request_after_window_expires(self):
        await self.limiter.acquire(123)
        await self.limiter.acquire(123)

        self.now += 60

        self.assertTrue((await self.limiter.acquire(123)).allowed)

    async def test_users_have_independent_limits(self):
        await self.limiter.acquire(123)
        await self.limiter.acquire(123)

        self.assertFalse((await self.limiter.acquire(123)).allowed)
        self.assertTrue((await self.limiter.acquire(456)).allowed)

    async def test_cleanup_removes_expired_users(self):
        await self.limiter.acquire(123)

        self.now += 60
        await self.limiter.cleanup()

        self.assertNotIn(123, self.limiter._requests)

    async def test_rejects_invalid_configuration(self):
        with self.assertRaises(ValueError):
            GeminiRateLimiter(max_requests=0)

        with self.assertRaises(ValueError):
            GeminiRateLimiter(window_seconds=0)

    async def test_retry_after_decreases_with_time(self):
        await self.limiter.acquire(123)
        await self.limiter.acquire(123)

        self.now += 10

        result = await self.limiter.acquire(123)

        self.assertFalse(result.allowed)
        self.assertEqual(result.retry_after_seconds, 50)

    async def test_sliding_window_expires_requests_individually(self):
        await self.limiter.acquire(123)

        self.now += 30
        await self.limiter.acquire(123)

        # The first request expires after 60 seconds,
        # but the second request is still inside the window.
        self.now += 30

        result = await self.limiter.acquire(123)

        self.assertTrue(result.allowed)

    async def test_cleanup_keeps_users_with_non_expired_requests(self):
        await self.limiter.acquire(123)

        self.now += 30
        await self.limiter.acquire(123)

        self.now += 30
        await self.limiter.cleanup()

        self.assertIn(123, self.limiter._requests)
        self.assertEqual(len(self.limiter._requests[123]), 1)

    async def test_concurrent_requests_respect_limit(self):
        limiter = GeminiRateLimiter(
            max_requests=3,
            window_seconds=60,
            clock=lambda: self.now,
        )

        results = await asyncio.gather(
            *(limiter.acquire(123) for _ in range(20))
        )

        allowed_count = sum(result.allowed for result in results)
        rejected_count = sum(not result.allowed for result in results)

        self.assertEqual(allowed_count, 3)
        self.assertEqual(rejected_count, 17)

    async def test_rejects_negative_configuration(self):
        with self.assertRaises(ValueError):
            GeminiRateLimiter(max_requests=-1)

        with self.assertRaises(ValueError):
            GeminiRateLimiter(window_seconds=-1)


if __name__ == "__main__":
    unittest.main()
