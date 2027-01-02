import asyncio
import unittest
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import httpx

from app import handlers


class TestButtonHandlerAI(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.user_id = 12345
        self.token = "test-token"
        self.ocr_text = "Bought 2 BTC at 50000 USD"

        # Database
        self.db = MagicMock()
        self.db.get_language.return_value = "en"

        # Gemini extractor
        self.extractor = MagicMock()

        # Rate limiter
        self.limiter = MagicMock()
        self.limiter.cleanup = AsyncMock()
        self.limiter.acquire = AsyncMock(
            return_value=SimpleNamespace(
                allowed=True,
                retry_after_seconds=0,
            )
        )

        # Telegram callback query
        self.query = MagicMock()
        self.query.data = f"screenshot:ai:{self.token}"
        self.query.answer = AsyncMock()
        self.query.edit_message_text = AsyncMock()
        self.query.message = MagicMock()

        # Telegram update
        self.update = MagicMock()
        self.update.callback_query = self.query
        self.update.effective_user.id = self.user_id
        self.update.effective_chat.type = "private"

        # Application context
        self.context = MagicMock()
        self.context.application.bot_data = {
            "database": self.db,
            "gemini_extractor": self.extractor,
            "gemini_rate_limiter": self.limiter,
        }
        self.context.user_data = {
            "pending_screenshot_transaction": {
                "token": self.token,
                "ocr_text": self.ocr_text,
            }
        }

        # Successful Gemini response
        self.ai_result = {
            "transaction_type": "BUY",
            "symbol": "BTC",
            "quantity": Decimal("2"),
            "unit_price": Decimal("50000"),
            "total_cost": Decimal("100000"),
        }

    # Create a ServerError with a selected HTTP status code
    def make_server_error(self, status_code):
        exc = handlers.ServerError.__new__(handlers.ServerError)
        Exception.__init__(exc, f"HTTP {status_code}")
        exc.code = status_code
        return exc

    async def run_handler(self):
        await handlers.button_handler(self.update, self.context)

    @patch("app.handlers.translate", side_effect=lambda language, key, **kwargs: key)
    @patch("app.handlers.screenshot_ai_confirmation_keyboard")
    @patch("app.handlers.asyncio.to_thread", new_callable=AsyncMock)
    async def test_success_sets_done_token(self, mock_to_thread, mock_keyboard, mock_translate):
        mock_to_thread.return_value = self.ai_result

        await self.run_handler()

        mock_to_thread.assert_awaited_once_with(
            self.extractor.extract,
            self.ocr_text,
        )
        self.assertEqual(
            self.context.user_data["gemini_done_token"],
            self.token,
        )
        self.assertNotIn(
            "gemini_processing_token",
            self.context.user_data,
        )
        self.query.edit_message_text.assert_awaited()

    @patch("app.handlers.translate", side_effect=lambda language, key, **kwargs: key)
    @patch("app.handlers.asyncio.to_thread", new_callable=AsyncMock)
    async def test_double_click_during_processing_calls_gemini_once(
        self,
        mock_to_thread,
        mock_translate,
    ):
        started = asyncio.Event()
        release = asyncio.Event()

        async def slow_gemini(*args):
            started.set()
            await release.wait()
            return self.ai_result

        mock_to_thread.side_effect = slow_gemini

        first_task = asyncio.create_task(self.run_handler())

        # Wait until the first request has passed the processing lock
        await asyncio.wait_for(started.wait(), timeout=2)

        # Simulate the second callback while Gemini is still processing
        await self.run_handler()

        self.assertEqual(mock_to_thread.await_count, 1)
        self.assertEqual(
            self.context.user_data["gemini_processing_token"],
            self.token,
        )

        release.set()
        await first_task

        self.assertEqual(mock_to_thread.await_count, 1)
        self.assertNotIn(
            "gemini_processing_token",
            self.context.user_data,
        )

    @patch("app.handlers.translate", side_effect=lambda language, key, **kwargs: key)
    @patch("app.handlers.asyncio.to_thread", new_callable=AsyncMock)
    async def test_second_click_after_success_does_not_call_gemini_again(self, mock_to_thread, mock_translate):
        mock_to_thread.return_value = self.ai_result

        await self.run_handler()
        await self.run_handler()

        mock_to_thread.assert_awaited_once()
        self.assertEqual(
            self.context.user_data["gemini_done_token"],
            self.token,
        )

    @patch("app.handlers.translate", side_effect=lambda language, key, **kwargs: key)
    @patch("app.handlers.screenshot_ai_keyboard")
    @patch("app.handlers.asyncio.to_thread", new_callable=AsyncMock)
    async def test_server_error_503_releases_lock_and_allows_retry(self, mock_to_thread, mock_retry_keyboard, mock_translate):
        mock_to_thread.side_effect = self.make_server_error(503)

        await self.run_handler()

        self.assertNotIn(
            "gemini_processing_token",
            self.context.user_data,
        )
        self.assertNotIn(
            "gemini_done_token",
            self.context.user_data,
        )
        self.query.edit_message_text.assert_awaited()
        mock_retry_keyboard.assert_called_with(self.token, "en")

        # A retry should be able to start another request.
        mock_to_thread.side_effect = None
        mock_to_thread.return_value = self.ai_result

        await self.run_handler()

        self.assertEqual(mock_to_thread.await_count, 2)
        self.assertEqual(
            self.context.user_data["gemini_done_token"],
            self.token,
        )

    @patch("app.handlers.translate", side_effect=lambda language, key, **kwargs: key)
    @patch("app.handlers.screenshot_ai_keyboard")
    @patch("app.handlers.asyncio.to_thread", new_callable=AsyncMock)
    async def test_timeout_releases_lock_and_allows_retry(self, mock_to_thread, mock_retry_keyboard, mock_translate):
        mock_to_thread.side_effect = httpx.TimeoutException(
            "Gemini request timed out"
        )

        await self.run_handler()

        self.assertNotIn(
            "gemini_processing_token",
            self.context.user_data,
        )
        self.assertNotIn(
            "gemini_done_token",
            self.context.user_data,
        )
        self.query.edit_message_text.assert_awaited()
        mock_retry_keyboard.assert_called_with(self.token, "en")

        # Verify retry after timeout.
        mock_to_thread.side_effect = None
        mock_to_thread.return_value = self.ai_result

        await self.run_handler()

        self.assertEqual(mock_to_thread.await_count, 2)
        self.assertEqual(
            self.context.user_data["gemini_done_token"],
            self.token,
        )

    @patch("app.handlers.translate", side_effect=lambda language, key, **kwargs: key)
    @patch("app.handlers.asyncio.to_thread", new_callable=AsyncMock)
    async def test_rate_limiter_rejection_does_not_call_gemini(self, mock_to_thread, mock_translate):
        self.limiter.acquire.return_value = SimpleNamespace(
            allowed=False,
            retry_after_seconds=30,
        )

        await self.run_handler()

        mock_to_thread.assert_not_awaited()
        self.limiter.cleanup.assert_awaited_once()
        self.limiter.acquire.assert_awaited_once_with(self.user_id)

        self.assertNotIn(
            "gemini_processing_token",
            self.context.user_data,
        )
        self.assertNotIn(
            "gemini_done_token",
            self.context.user_data,
        )


if __name__ == "__main__":
    unittest.main()
