import json
import unittest
from decimal import Decimal
from unittest.mock import MagicMock, patch

from services.gemini_transaction_extractor import (
    GeminiTransactionExtractor,
)


class TestGeminiTransactionExtractor(unittest.TestCase):
    @patch("services.gemini_transaction_extractor.genai.Client")
    def setUp(self, mock_client_class):
        self.mock_client = mock_client_class.return_value
        self.extractor = GeminiTransactionExtractor(
            api_key="test-api-key",
            model="test-model",
        )

    def _set_response(self, payload):
        response = MagicMock()
        response.text = json.dumps(payload)
        self.mock_client.models.generate_content.return_value = response

    def test_extract_valid_buy(self):
        self._set_response({
            "transaction_type": "BUY",
            "symbol": "BTC",
            "quantity": "0.001",
            "unit_price": "50000",
        })

        result = self.extractor.extract("Kupiono 0.001 BTC po 50000 USDC")

        self.assertEqual(result["transaction_type"], "BUY")
        self.assertEqual(result["symbol"], "BTC")
        self.assertEqual(result["quantity"], Decimal("0.001"))
        self.assertEqual(result["unit_price"], Decimal("50000"))
        self.assertEqual(result["total_cost"], Decimal("50.000"))

    def test_extract_valid_sell(self):
        self._set_response({
            "transaction_type": "SELL",
            "symbol": "ETH",
            "quantity": "2",
            "unit_price": "3000",
        })

        result = self.extractor.extract("Sold 2 ETH at 3000 USDC")

        self.assertEqual(result["transaction_type"], "SELL")
        self.assertEqual(result["total_cost"], Decimal("6000"))

    def test_missing_quantity_is_allowed(self):
        self._set_response({
            "transaction_type": "BUY",
            "symbol": "BTC",
            "quantity": "",
            "unit_price": "50000",
        })

        result = self.extractor.extract("BTC transaction")

        self.assertIsNone(result["quantity"])
        self.assertIsNone(result["total_cost"])

    def test_invalid_decimal_is_rejected(self):
        self._set_response({
            "transaction_type": "BUY",
            "symbol": "BTC",
            "quantity": "abc",
            "unit_price": "50000",
        })

        with self.assertRaises(ValueError):
            self.extractor.extract("BTC transaction")

    def test_invalid_json_is_rejected(self):
        response = MagicMock()
        response.text = "{invalid json"
        self.mock_client.models.generate_content.return_value = response

        with self.assertRaises(ValueError):
            self.extractor.extract("BTC transaction")

    def test_empty_ocr_text_is_rejected(self):
        with self.assertRaises(ValueError):
            self.extractor.extract("   ")

        self.mock_client.models.generate_content.assert_not_called()

    def test_extract_none_type(self):
        self._set_response({
            "transaction_type": "NONE",
            "symbol": "",
            "quantity": "",
            "unit_price": "",
        })

        result = self.extractor.extract("Unrelated screenshot text")

        self.assertEqual(result["transaction_type"], "NONE")
        self.assertEqual(result["symbol"], "")
        self.assertIsNone(result["quantity"])
        self.assertIsNone(result["unit_price"])
        self.assertIsNone(result["total_cost"])

    def test_invalid_transaction_type_is_rejected(self):
        self._set_response({
            "transaction_type": "TRANSFER",
            "symbol": "BTC",
            "quantity": "1",
            "unit_price": "100",
        })

        with self.assertRaises(ValueError):
            self.extractor.extract("BTC transaction")

    def test_missing_required_field_is_rejected(self):
        self._set_response({
            "transaction_type": "BUY",
            "symbol": "BTC",
            "quantity": "1",
        })

        with self.assertRaises(ValueError):
            self.extractor.extract("BTC transaction")

    def test_non_string_symbol_is_rejected(self):
        self._set_response({
            "transaction_type": "BUY",
            "symbol": None,
            "quantity": "1",
            "unit_price": "100",
        })

        with self.assertRaises(ValueError):
            self.extractor.extract("BTC transaction")

    def test_zero_quantity_is_rejected(self):
        self._set_response({
            "transaction_type": "BUY",
            "symbol": "BTC",
            "quantity": "0",
            "unit_price": "100",
        })

        with self.assertRaises(ValueError):
            self.extractor.extract("BTC transaction")

    def test_negative_unit_price_is_rejected(self):
        self._set_response({
            "transaction_type": "BUY",
            "symbol": "BTC",
            "quantity": "1",
            "unit_price": "-100",
        })

        with self.assertRaises(ValueError):
            self.extractor.extract("BTC transaction")

    def test_infinite_decimal_is_rejected(self):
        self._set_response({
            "transaction_type": "BUY",
            "symbol": "BTC",
            "quantity": "Infinity",
            "unit_price": "100",
        })

        with self.assertRaises(ValueError):
            self.extractor.extract("BTC transaction")

    def test_empty_ai_response_is_rejected(self):
        response = MagicMock()
        response.text = ""
        self.mock_client.models.generate_content.return_value = response

        with self.assertRaises(ValueError):
            self.extractor.extract("BTC transaction")

    def test_json_array_is_rejected(self):
        response = MagicMock()
        response.text = json.dumps([
            "BUY",
            "BTC",
            "1",
            "100",
        ])
        self.mock_client.models.generate_content.return_value = response

        with self.assertRaises(ValueError):
            self.extractor.extract("BTC transaction")


if __name__ == "__main__":
    unittest.main()
