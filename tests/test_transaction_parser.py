
import unittest
from decimal import Decimal

from services.transaction_parser import TransactionParser


class TestTransactionParser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser = TransactionParser()

    def assert_decimal_equal(self, actual, expected):
        self.assertIsNotNone(actual)
        self.assertEqual(Decimal(str(actual)), Decimal(expected))

    def assert_transaction(
        self,
        text,
        transaction_type,
        symbol,
        quantity,
        unit_price,
    ):
        result = self.parser.parse(text)

        self.assertEqual(result["transaction_type"], transaction_type)
        self.assertEqual(result["symbol"], symbol)
        self.assert_decimal_equal(result["quantity"], quantity)
        self.assert_decimal_equal(result["unit_price"], unit_price)

        expected_total = Decimal(quantity) * Decimal(unit_price)
        self.assert_decimal_equal(result["total_cost"], expected_total)

        return result

    # ---------------------------------------------------------
    # Polish OCR
    # ---------------------------------------------------------
    def test_polish_notification_buy(self):
        text = """
        Zlecenie zrealizowane 32 mi
        uz Twoje zlecenie na kup 0,00100331
        mm BTC/USDC wcenie 48 220 zostat
        zrealizowane. 4
        """

        self.assert_transaction(
            text=text,
            transaction_type="BUY",
            symbol="BTC",
            quantity="0.00100331",
            unit_price="48220",
        )

    def test_polish_transaction_details_buy(self):
        text = """
        14:24\\ wl >
        < Szczegóły zlecenia
        BTC/USDC Handel >
        Zakup
        Status © Wypełnione
        Typ zlecenia Tylko publikuj
        Kwota zlecenia 0,00100331 BTC
        Cena zlec. 48 220 USDC
        Wypełnione 0,00100331 BTC
        Cena wypełnienia 48 220 USDC
        Wartość zlecenia €44,54
        Wypełniona wartość €44,54
        Łącznie zleceń 48,37 USDC
        Handluj za pomocą USDC
        Optata -0,0000008 BTC
        Czas utworzenia 10.12, 13:47:55
        Numer zlecenia 4100 Amp <:fov
        Wypełnij szczegóły
        Kwota (BTC) Cena (USDC) Opłata (BTC)
        0,00100331 48 220 -0,0000008
        10.12.2026, 13:51:03
        """

        self.assert_transaction(
            text=text,
            transaction_type="BUY",
            symbol="BTC",
            quantity="0.00100331",
            unit_price="48220",
        )

    def test_polish_sell_banner(self):
        text = """
        STRK/USDC Wypetnione
        Zaaw.zl. Sprzedaż 07.11, 19:48:29

        Kwota zlecenia Wypełnione (STRK) Cena wypełnienia
        (STRK) 18,7951 0,04039
        18,7951
        """

        self.assert_transaction(
            text=text,
            transaction_type="SELL",
            symbol="STRK",
            quantity="18.7951",
            unit_price="0.04039",
        )

    def test_polish_buy_banner(self):
        text = """
        STRK/USDC Wypetnione
        Zaaw. Z|. Zakup 07.11, 19:47:40

        Kwota zlecenia Wypełnione (STRK) Cena wypełnienia
        (STRK) 10 0,04046
        10
        """

        self.assert_transaction(
            text=text,
            transaction_type="BUY",
            symbol="STRK",
            quantity="10",
            unit_price="0.04046",
        )

    def test_polish_link_transaction_details_buy(self):
        text = """
        13:53 3 a >
        < Szczegóły zlecenia
        LINK/USDC Handel >
        Zakup
        Status © Wypełnione
        Typ zlecenia Tylko publikuj
        Kwota zlecenia 3,2406 LINK
        Cena zlec. 7,52 USDC
        Wypełnione 3,2406 LINK
        Cena wypełnienia 7,52 USDC
        Wartość zlecenia €22,71
        Wypełniona wartość €22,71
        Łącznie zleceń 24,36 USDC
        Handluj za pomocą USDC
        Opłata -0,00259248 LINK
        Czas utworzenia 06.12, 19:10:40
        Numer zlecenia 4163374879976566785 []
        Wypełnij szczegóły
        Kwota (LINK) Cena (USDC) Opłata (LINK)
        3,2406 7,52 -0,00259248
        06.12.2026, 19:27:14
        """

        self.assert_transaction(
            text=text,
            transaction_type="BUY",
            symbol="LINK",
            quantity="3.2406",
            unit_price="7.52",
        )

    def test_polish_sell_banner_with_extra_fee_value(self):
        text = """
        STRK/USDC Wypetnione
        Zaaw.zl. Sprzedaż 07.11, 19:48:29

        Kwota zlecenia Wypełnione (STRK) Cena wypełnienia
        (STRK) 18,7951 0,04039 18,7951
        Fee 0,01
        """

        self.assert_transaction(
            text=text,
            transaction_type="SELL",
            symbol="STRK",
            quantity="18.7951",
            unit_price="0.04039",
        )

    def test_polish_sell_banner_without_repeated_quantity(self):
        text = """
        STRK/USDC Wypetnione
        Zaaw.zl. Sprzedaż 07.11, 19:48:29

        Kwota zlecenia Wypełnione (STRK) Cena wypełnienia
        (STRK) 18,7951 0,04039
        Fee 0,01
        """

        self.assert_transaction(
            text=text,
            transaction_type="SELL",
            symbol="STRK",
            quantity="18.7951",
            unit_price="0.04039",
        )

    def test_okx_dark_banner_buy_xlm(self):
        text = (
            "XLM/USDC Wypetnione\n"
            "Zaaw.zl. Zakup 21.11, 03:40:12\n\n"
            "Kwota zlecenia (XLM) Wypetnione (XLM) "
            "Cena wypetnienia\n"
            "242,78 242,78 0,1262"
        )

        self.assert_transaction(
            text=text,
            transaction_type="BUY",
            symbol="XLM",
            quantity="242.78",
            unit_price="0.1262",
        )

    def test_okx_dark_banner_buy_eth(self):
        text = (
            "ETH/USDC Wypelnione\n"
            "Zaaw.zl. Zakup 20.11, 18:03:47\n\n"
            "Kwota zlecenia (ETH) Wypelnione (ETH) "
            "Cena wypelnienia\n"
            "0,018797 0,018797 1630"
        )

        self.assert_transaction(
            text=text,
            transaction_type="BUY",
            symbol="ETH",
            quantity="0.018797",
            unit_price="1630",
        )

    # ---------------------------------------------------------
    # English OCR
    # ---------------------------------------------------------

    def test_english_transaction_details_buy(self):
        text = """
        15:55 N NSG
        < Order details
        BTC/USDC Trade >
        Buy
        Status © Filled
        Order type Post Only
        Order amount 0.00100331 BTC
        Order price 48,220 USDC
        Filled 0.00100331 BTC
        Fill price 48,220 USDC
        Order value €45.07
        Filled value €45.07
        Order total 48.37 USDC
        Trade with USDC
        Fee -0.0000008 BTC
        Creation time 12/10, 13:47:55
        Order number 4174321519361110017
        Fill details
        Amount (BTC) Price (USDC) Fee (BTC)
        0.00100331 48,220 -0.0000008
        12/10/2026, 13:51:03
        """

        self.assert_transaction(
            text=text,
            transaction_type="BUY",
            symbol="BTC",
            quantity="0.00100331",
            unit_price="48220",
        )

    def test_english_sell_banner(self):
        text = """
        STRK/USDC Filled
        Advanced limit Sell 11/07, 19:48:29

        Order amount (STRK) _ Filled (STRK) Fill price
        18.7951 18.7951 0.04039
        """

        self.assert_transaction(
            text=text,
            transaction_type="SELL",
            symbol="STRK",
            quantity="18.7951",
            unit_price="0.04039",
        )

    def test_english_buy_banner(self):
        text = """
        BTC/USDC Filled
        Advanced limit Buy 12/10, 13:51:03

        Order amount (BTC) Filled (BTC) Fill price
        0.00100331 0.00100331 48,220
        """

        self.assert_transaction(
            text=text,
            transaction_type="BUY",
            symbol="BTC",
            quantity="0.00100331",
            unit_price="48220",
        )

    def test_english_transaction_details_sell(self):
        text = """
        15:55 N NSG
        < Order details
        STRK/USDC Trade >
        Sell
        Status © Filled
        Order type Post Only
        Order amount 18.7951 STRK
        Order price 0.04039 USDC
        Filled 18.7951 STRK
        Fill price 0.04039 USDC
        Order value €0.71
        Filled value €0.71
        Order total 0.75 USDC
        Receive USDC
        Fee -0.0006073 USDC
        Creation time 11/07, 19:48:29
        Order number 4079377044994625536
        Fill details
        Amount (STRK) Price (USDC) Fee (USDC)
        18.7951 0.04039 -0.0006073
        11/07/2026, 19:48:29
        """

        self.assert_transaction(
            text=text,
            transaction_type="SELL",
            symbol="STRK",
            quantity="18.7951",
            unit_price="0.04039",
        )

    # ---------------------------------------------------------
    # Price priority test
    # ---------------------------------------------------------
    def test_fill_price_has_priority_over_order_price(self):
        text = """
        BTC/USDC Trade
        Buy
        Status Filled
        Order amount 0.001 BTC
        Order price 49000 USDC
        Filled 0.001 BTC
        Fill price 48220 USDC
        Fee 1.25 USDC
        Order value 49.00 USDC
        """

        self.assert_transaction(
            text=text,
            transaction_type="BUY",
            symbol="BTC",
            quantity="0.001",
            unit_price="48220",
        )

    # ---------------------------------------------------------
    # Bybit OCR
    # ---------------------------------------------------------
    def test_bybit_notification_buy_sol(self):
        text = """
        SOL/USDT teraz
        Buy order fully filled. (Filled 0.3175 SOL
        at 85.55 USDT)
        """

        self.assert_transaction(
            text=text,
            transaction_type="BUY",
            symbol="SOL",
            quantity="0.3175",
            unit_price="85.55",
        )

    def test_bybit_notification_buy_xlm(self):
        text = """
        XLM/USDT 5 min temu
        Buy order fully filled. (Filled 348.6 XLM at
        0.159 USDT)
        """

        self.assert_transaction(
            text=text,
            transaction_type="BUY",
            symbol="XLM",
            quantity="348.6",
            unit_price="0.159",
        )

    def test_bybit_notification_buy_bnb(self):
        text = """
        BNB/USDT 15 min temu
        Buy order fully filled. (Filled 0.0035 BNB
        at 616.3 USDT)
        """

        self.assert_transaction(
            text=text,
            transaction_type="BUY",
            symbol="BNB",
            quantity="0.0035",
            unit_price="616.3",
        )

    def test_bybit_details_banner_buy_btc(self):
        text = """
        BTC/USDT Buy
        Order Type Limit
        Avg. Filled Price/Order Price 46,800.1/46,800.1
        Filled/Order Quantity 0.000022/0.000022 BTC
        TP/SL Trigger Price aaa
        Status Filled
        """

        self.assert_transaction(
            text=text,
            transaction_type="BUY",
            symbol="BTC",
            quantity="0.000022",
            unit_price="46800.1",
        )

    def test_bybit_transaction_details_buy_btc(self):
        text = """
        Details
        BTC/USDT Filled
        Order Type/Direction Limit / Buy
        TP/SL Trigger Price --/--
        TP/SL Order Price --|--
        Order Price 46,800.1
        Avg. Filled Price 46,800.1
        Order Qty 0.000022 BTC
        Traded Qty 0.000022 BTC
        Filled Value 1.0296022 USDT
        Time Created 2026-12-23 15:20:20
        End Time 2026-12-23 15:21:42
        Order ID 60872448
        Filled History
        Filled Price 46,800.1
        Traded Qty 0.000022 BTC
        Filled Value 1.0296022 USDT
        Fee 0.000000022 BTC
        Filled Time 2026-12-23 15:21:42
        Transaction ID/Role 17247276 | Maker
        """

        self.assert_transaction(
            text=text,
            transaction_type="BUY",
            symbol="BTC",
            quantity="0.000022",
            unit_price="46800.1",
        )

    def test_bybit_banner_buy_with_ocr_error(self):
        text = """
        BTC/USDT ®uy

        Order Type Limit
        Avg. Filled Price/Order Price 46,800.1/46,800.1
        Filled/Order Quantity 0.000022/0.000022 BTC
        TP/SL Trigger Price ZEE
        Status Filled
        """

        self.assert_transaction(
            text=text,
            transaction_type="BUY",
            symbol="BTC",
            quantity="0.000022",
            unit_price="46800.1",
        )

    # ---------------------------------------------------------
    # Normalization OCR
    # ---------------------------------------------------------
    def test_normalize_ocr_text_replaces_special_spaces_and_newlines(self):
        text = "  Order amount\u00a0(BTC)  \r\n0.00100331  "

        expected = (
            "Order amount (BTC)\n"
            "0.00100331"
        )

        actual = self.parser.normalize_ocr_text(text)

        self.assertEqual(actual, expected)

    def test_normalize_ocr_text_returns_empty_string_for_invalid_input(self):
        self.assertEqual(self.parser.normalize_ocr_text(None), "")
        self.assertEqual(self.parser.normalize_ocr_text(""), "")
        self.assertEqual(self.parser.normalize_ocr_text("   "), "")

    # ---------------------------------------------------------
    # Edge cases — uncompleted and invalid data
    # ---------------------------------------------------------
    def test_empty_text_returns_warnings(self):
        result = self.parser.parse("")

        self.assertIsNone(result["transaction_type"])
        self.assertIsNone(result["symbol"])
        self.assertIsNone(result["quantity"])
        self.assertIsNone(result["unit_price"])
        self.assertIsNone(result["total_cost"])
        self.assertTrue(result["warnings"])

    def test_text_without_transaction_type(self):
        text = """
        BTC/USDC
        Order amount 0.001 BTC
        Fill price 48220 USDC
        """

        result = self.parser.parse(text)

        self.assertIsNone(result["transaction_type"])
        self.assertEqual(result["symbol"], "BTC")
        self.assert_decimal_equal(result["quantity"], "0.001")
        self.assert_decimal_equal(result["unit_price"], "48220")

    def test_text_without_symbol(self):
        text = """
        Buy
        Order amount 0.001 BTC
        Fill price 48220 USDC
        """

        result = self.parser.parse(text)

        self.assertEqual(result["transaction_type"], "BUY")
        self.assertEqual(result["symbol"], "BTC")

    def test_text_without_quantity(self):
        text = """
        BTC/USDC
        Buy
        Fill price 48220 USDC
        """

        result = self.parser.parse(text)

        self.assertEqual(result["transaction_type"], "BUY")
        self.assertEqual(result["symbol"], "BTC")
        self.assertIsNone(result["quantity"])

    def test_text_without_price(self):
        text = """
        BTC/USDC
        Buy
        Order amount 0.001 BTC
        """

        result = self.parser.parse(text)

        self.assertEqual(result["transaction_type"], "BUY")
        self.assertEqual(result["symbol"], "BTC")
        self.assert_decimal_equal(result["quantity"], "0.001")
        self.assertIsNone(result["unit_price"])
        self.assertIsNone(result["total_cost"])

    def test_zero_quantity_is_not_accepted(self):
        text = """
        BTC/USDC
        Buy
        Order amount 0 BTC
        Fill price 48220 USDC
        """

        result = self.parser.parse(text)

        self.assertTrue(
            result["quantity"] is None or result["quantity"] <= 0,
            f"Parser returned invalid quantity: {result['quantity']}",
        )
        self.assertIsNone(result["total_cost"])

    def test_zero_price_is_not_accepted(self):
        text = """
        BTC/USDC
        Buy
        Order amount 0.001 BTC
        Fill price 0 USDC
        """

        result = self.parser.parse(text)

        self.assertTrue(
            result["unit_price"] is None or result["unit_price"] <= 0,
            f"Parser returned invalid price: {result['unit_price']}",
        )
        self.assertIsNone(result["total_cost"])

    def test_unknown_text_does_not_create_transaction(self):
        result = self.parser.parse("random unreadable OCR text")

        self.assertIsNone(result["transaction_type"])
        self.assertIsNone(result["symbol"])
        self.assertIsNone(result["quantity"])
        self.assertIsNone(result["unit_price"])
        self.assertIsNone(result["total_cost"])
        self.assertTrue(result["warnings"])

    def test_parse_ocr_number_formats(self):
        test_cases = [
            ("48,220", "48220"),
            ("48 220", "48220"),
            ("0,00100331", "0.00100331"),
            ("0.00100331", "0.00100331"),
            ("1.234,56", "1234.56"),
            ("1,234.56", "1234.56"),
        ]

        for raw_value, expected in test_cases:
            with self.subTest(raw_value=raw_value):
                actual = self.parser.parse_ocr_number(raw_value)
                self.assertEqual(actual, Decimal(expected))


if __name__ == "__main__":
    unittest.main()
