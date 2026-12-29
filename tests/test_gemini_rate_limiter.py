import unittest

from services.gemini_rate_limiter import GeminiRateLimiter


class TestGeminiRateLimiter(unittest.TestCase):
    def setUp(self):
        self.now = 1000.0
        self.limiter = GeminiRateLimiter(
            max_requests=2,
            window_seconds=60,
            clock=lambda: self.now,
        )

    def test_allows_requests_within_limit(self):
        self.assertTrue(self.limiter.acquire(123).allowed)
        self.assertTrue(self.limiter.acquire(123).allowed)

    def test_blocks_request_over_limit(self):
        self.limiter.acquire(123)
        self.limiter.acquire(123)

        result = self.limiter.acquire(123)

        self.assertFalse(result.allowed)
        self.assertEqual(result.retry_after_seconds, 60)

    def test_allows_request_after_window_expires(self):
        self.limiter.acquire(123)
        self.limiter.acquire(123)

        self.now += 60

        self.assertTrue(self.limiter.acquire(123).allowed)

    def test_users_have_independent_limits(self):
        self.limiter.acquire(123)
        self.limiter.acquire(123)

        self.assertFalse(self.limiter.acquire(123).allowed)
        self.assertTrue(self.limiter.acquire(456).allowed)

    def test_rejects_invalid_configuration(self):
        with self.assertRaises(ValueError):
            GeminiRateLimiter(max_requests=0)

        with self.assertRaises(ValueError):
            GeminiRateLimiter(window_seconds=0)


if __name__ == "__main__":
    unittest.main()
