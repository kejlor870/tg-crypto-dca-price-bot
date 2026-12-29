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


if __name__ == "__main__":
    unittest.main()
