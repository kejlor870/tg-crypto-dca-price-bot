from __future__ import annotations

import logging
import re
from decimal import Decimal, InvalidOperation

from app.translations import translate

logger = logging.getLogger(__name__)

# Add new languages without duplicating the parsing logic
PARSER_PATTERNS = {
    "pl": {
        "buy": r"\b(?:kup|kupno|zakup|kupiono|kupiony)\b",
        "sell": r"\b(?:sprzedaj|sprzedaż|sprzedano|sprzedany)\b",
        "filled_status": r"\b(?:wype[łt]nione|zrealizowane|wykonane)\b",
        "order_amount": r"kwota\s+zlecenia",
        "filled_amount": r"wype[łt]nione",
        "fill_price": r"cena\s+wype[łt]nienia",
        "order_price": r"cena\s+zlecenia|cena\s+zlec\.",
        "executed_price": (
            r"cena\s+wype[łt]nienia"
            r"|średnia\s+cena\s+wykonania"
            r"|w\s*cenie"
        ),
        "receiving_amount": r"otrzymano|otrzymujesz|otrzymywana\s+ilość",
        "amount": r"ilość|kwota",
        "fee": r"opłata|prowizja",
        "total": r"łącznie|całkowita\s+wartość|wartość\s+zlecenia",
        "for_price": r"za\s+cenę|w\s+cenie",
    },
    "en": {
        "buy": r"\b(?:buy|purchase|bought)\b",
        "sell": r"\b(?:sell|sold|sale)\b",
        "filled_status": r"\b(?:filled|executed|completed)\b",
        "order_amount": r"order\s+amount",
        "filled_amount": (
            r"filled(?:\s+quantity|\s+amount)?"
            r"|traded\s+qty"
            r"|order\s+qty"
        ),
        "fill_price": r"fill\s+price",
        "order_price": r"order\s+price",
        "executed_price": (
            r"fill\s+price"
            r"|average\s+filled\s+price"
            r"|execution\s+price"
            r"|quoted\s+price"
            r"|at\s+a\s+price\s+of"
        ),
        "receiving_amount": r"receiving|receive|received",
        "amount": r"amount|quantity",
        "fee": r"fee|commission",
        "total": r"total|total\s+cost|filled\s+value|order\s+value",
        "for_price": r"\b(?:for|at)\b",
    },
}

SUPPORTED_CURRENCIES = r"(?:USDC|USDT|USD|EUR|CAD|PLN)"


class TransactionParser:

    # Parse OCR numbers with decimal or thousands separators.
    @staticmethod
    def parse_ocr_number(value: str) -> Decimal:
        value = value.replace("\u00a0", " ")
        value = value.replace("\u202f", " ")
        value = value.replace(" ", "").strip()

        if "," in value and "." in value:
            # The last separator is assumed to be the decimal separator
            if value.rfind(",") > value.rfind("."):
                value = value.replace(".", "")
                value = value.replace(",", ".")
            else:
                value = value.replace(",", "")

        elif "," in value:
            integer_part, fractional_part = value.rsplit(",", 1)

            # Examples:
            # 0,00100331 -> 0.00100331
            # 18,7951    -> 18.7951
            # 48,220     -> 48220
            if integer_part == "0" or len(fractional_part) != 3:
                value = integer_part + "." + fractional_part
            else:
                value = integer_part + fractional_part

        return Decimal(value)

    # Normalize OCR text while preserving line structure
    @staticmethod
    def normalize_ocr_text(text: str) -> str:
        if not isinstance(text, str):
            return ""

        text = (
            text.replace("\u00a0", " ")  # Non-breaking space
            .replace("\u202f", " ")  # Narrow non-breaking space
            .replace("\r\n", "\n")  # Windows line endings
            .replace("\r", "\n")  # Other line endings
            .replace("\x0c", "\n")  # OCR page separator
        )

        # Remove trailing spaces but preserve line breaks and layout
        lines = [line.rstrip() for line in text.split("\n")]

        return "\n".join(lines).strip()

    # Detect transaction TYPE using all configured languages patterns
    @staticmethod
    def detect_transaction_type(text: str) -> str | None:
        # Bybit banner: OCR may misread the Buy chip as ®uy
        if re.search(
            r"\b[A-Z0-9]{2,12}/[A-Z0-9]{2,12}\s+®uy\b",
            text,
            re.IGNORECASE,
        ):
            return "BUY"

        for patterns in PARSER_PATTERNS.values():
            # Search for BUY
            if re.search(patterns["buy"], text, re.IGNORECASE):
                return "BUY"

            # Search for SELL
            if re.search(patterns["sell"], text, re.IGNORECASE):
                return "SELL"

        return None

    # Detect the base asset SYMBOL from a pair such as BTC/USDC.
    @staticmethod
    def detect_symbol(text: str) -> str | None:
        # Detect the base asset from a pair such as BTC/USDC.
        pair_match = re.search(
            r"\b([A-Z0-9]{2,12})\s*/\s*([A-Z0-9]{2,12})\b",
            text,
            re.IGNORECASE,
        )

        if pair_match:
            return pair_match.group(1).upper()

        # Fallback: detect an asset after a quantity, e.g. 0.001 BTC.
        symbol_match = re.search(
            r"\b\d+(?:[.,]\d+)?\s+([A-Z][A-Z0-9]{1,11})\b",
            text,
        )

        if symbol_match:
            return symbol_match.group(1).upper()

        return None

    # Helper func for detecting banner values,
    #   Detect quantity and unit price from a transaction banner.
    @staticmethod
    def _detect_banner_values(text: str) -> tuple[Decimal, Decimal] | None:
        number_pattern = r"\d+(?:(?:[.,]\d+)|(?:[ \u00a0\u202f]\d{3}))*"

        # OKX dark theme: table headers and values are on separate lines.
        okx_table_match = re.search(
            r"Kwota\s+zlecenia\s*\([A-Z0-9]+\)\s+"
            r"Wype(?:[łt]|l)nione\s*\([A-Z0-9]+\)\s+"
            r"Cena\s+wype(?:[łt]|l)nienia\s*\r?\n"
            rf"\s*({number_pattern})\s+"
            rf"({number_pattern})\s+"
            rf"({number_pattern})",
            text,
            re.IGNORECASE,
        )

        if okx_table_match:
            try:
                quantity = TransactionParser.parse_ocr_number(
                    okx_table_match.group(2)
                )
                unit_price = TransactionParser.parse_ocr_number(
                    okx_table_match.group(3)
                )

                if quantity > 0 and unit_price > 0:
                    return quantity, unit_price

            except InvalidOperation:
                logger.debug(
                    "Could not parse OKX table banner values.",
                    exc_info=True,
                )

        # Detailed transaction screens use separate field labels.
        # They must be parsed by detect_quantity() and detect_unit_price().
        detail_labels = (
            "order price",
            "order value",
            "filled value",
            "creation time",
            "order number",
            "cena zlec.",
            "wartość zlecenia",
            "wypełniona wartość",
            "czas utworzenia",
            "numer zlecenia",
        )

        normalized_text = text.casefold()

        if any(label in normalized_text for label in detail_labels):
            return None

        order_amount_re = "(?:" + "|".join(
            patterns["order_amount"]
            for patterns in PARSER_PATTERNS.values()
        ) + ")"

        filled_amount_re = "(?:" + "|".join(
            patterns["filled_amount"]
            for patterns in PARSER_PATTERNS.values()
        ) + ")"

        fill_price_re = "(?:" + "|".join(
            patterns["fill_price"]
            for patterns in PARSER_PATTERNS.values()
        ) + ")"

        header_pattern = (
            order_amount_re
            + r"[\s\S]{0,150}?"
            + filled_amount_re
            + r"[\s\S]{0,100}?"
            + fill_price_re
        )

        header_match = re.search(
            header_pattern,
            text,
            re.IGNORECASE,
        )

        if not header_match:
            return None

        # Banner values should immediately follow the recognized header.
        # Do not interpret values from unrelated sections of the screen.
        banner_text = text[header_match.end():]

        values_match = re.match(
            r"\s*(?:\([A-Z0-9]+\)\s*)?"
            rf"({number_pattern})"
            r"\s+"
            rf"({number_pattern})"
            r"(?:\s+"
            rf"({number_pattern}))?",
            banner_text,
            re.IGNORECASE,
        )

        if not values_match:
            return None

        try:
            first = TransactionParser.parse_ocr_number(
                values_match.group(1)
            )
            second = TransactionParser.parse_ocr_number(
                values_match.group(2)
            )
            third_raw = values_match.group(3)

            if first <= 0 or second <= 0:
                return None

            # quantity, repeated quantity, unit price
            if second == first and third_raw is not None:
                third = TransactionParser.parse_ocr_number(third_raw)

                if third > 0:
                    return first, third

            # quantity, unit price, repeated quantity
            if third_raw is not None:
                third = TransactionParser.parse_ocr_number(third_raw)

                if third == first:
                    return first, second

            # quantity, unit price, without repeated quantity
            if third_raw is None:
                return first, second

        except InvalidOperation:
            logger.debug(
                "Could not parse transaction banner values.",
                exc_info=True,
            )

        return None

    # Detect QUANTITY
    @staticmethod
    def detect_quantity(text: str) -> Decimal | None:
        order_amount_labels = [
            patterns["order_amount"]
            for patterns in PARSER_PATTERNS.values()
        ]
        filled_amount_labels = [
            patterns["filled_amount"]
            for patterns in PARSER_PATTERNS.values()
        ]

        order_amount_re = "(?:" + "|".join(order_amount_labels) + ")"
        filled_amount_re = "(?:" + "|".join(filled_amount_labels) + ")"

        fill_price_labels = [
            patterns["fill_price"]
            for patterns in PARSER_PATTERNS.values()
        ]
        fill_price_re = "(?:" + "|".join(fill_price_labels) + ")"

        # Detect quantity from a transaction banner.
        banner_values = TransactionParser._detect_banner_values(text)

        if banner_values is not None:
            return banner_values[0]

        # Prefer executed quantity on transaction detail screens.
        filled_quantity_match = re.search(
            r"(?<![\w])"
            + filled_amount_re
            + r"\s+"
            + r"(\d+(?:(?:[.,]\d+)|(?:\s+\d{3}))*)"
            + r"\s+"
            + r"([A-Z][A-Z0-9]{1,11})"
            + r"\b",
            text,
            re.IGNORECASE,
        )

        if filled_quantity_match:
            try:
                quantity = TransactionParser.parse_ocr_number(
                    filled_quantity_match.group(1)
                )

                if quantity > 0:
                    return quantity
            except InvalidOperation:
                logger.warning("Could not parse filled quantity.")

        # Fallback to order amount, receiving amount or generic amount.
        receiving_amount_labels = [
            patterns["receiving_amount"]
            for patterns in PARSER_PATTERNS.values()
        ]
        amount_labels = [
            patterns["amount"]
            for patterns in PARSER_PATTERNS.values()
        ]

        receiving_amount_re = "(?:" + "|".join(receiving_amount_labels) + ")"
        amount_re = "(?:" + "|".join(amount_labels) + ")"

        quantity_match = re.search(
            r"(?:"
            + order_amount_re
            + r"|"
            + receiving_amount_re
            + r"|"
            + amount_re
            + r")"
            + r"\s*(?:\([A-Z0-9]+\))?\s*[:：]?\s*"
            + r"(\d+(?:[.,]\d+)*)",
            text,
            re.IGNORECASE,
        )

        # if not quantity_match:
        #     transaction_labels = [
        #         patterns["buy"] + "|" + patterns["sell"]
        #         for patterns in PARSER_PATTERNS.values()
        #     ]
        #     transaction_re = "(?:" + "|".join(transaction_labels) + ")"
        #
        #     quantity_match = re.search(
        #         transaction_re
        #         + r"[\s\S]{0,80}?"
        #         + r"(\d+(?:[.,]\d+)*)",
        #         text,
        #         re.IGNORECASE,
        #     )

        if not quantity_match:
            transaction_labels = [
                patterns["buy"] + "|" + patterns["sell"]
                for patterns in PARSER_PATTERNS.values()
            ]
            transaction_re = "(?:" + "|".join(transaction_labels) + ")"

            # Notification fallback: only search for quantity
            #   on the same line as the transaction type.
            quantity_match = re.search(
                transaction_re
                + r"[^\S\n]{1,20}"
                + r"(\d+(?:[.,]\d+)*)",
                text,
                re.IGNORECASE,
            )

        if quantity_match:
            try:
                quantity = TransactionParser.parse_ocr_number(
                    quantity_match.group(1)
                )

                if quantity > 0:
                    return quantity
            except InvalidOperation:
                logger.warning("Could not parse quantity.")

        return None

    # Detect the UNIT PRICE using known OCR labels
    @staticmethod
    def detect_unit_price(text: str) -> Decimal | None:
        order_price_labels = [
            patterns["order_price"]
            for patterns in PARSER_PATTERNS.values()
        ]
        executed_price_labels = [
            patterns["executed_price"]
            for patterns in PARSER_PATTERNS.values()
        ]

        order_price_re = "(?:" + "|".join(order_price_labels) + ")"
        executed_price_re = "(?:" + "|".join(executed_price_labels) + ")"

        # Banner values
        banner_values = TransactionParser._detect_banner_values(text)

        if banner_values is not None:
            return banner_values[1]

        # 3. Prefer executed/fill price labels
        number_pattern = r"(\d+(?:[.,]\d+)*(?:\s+\d{3})*)"

        # Bybit: Avg. Filled Price or
        # Avg. Filled Price/Order Price.
        bybit_filled_price_match = re.search(
            r"\bavg\.?\s+filled\s+price"
            r"(?:\s*/\s*order\s+price)?"
            r"\s*[:：]?\s*"
            + number_pattern,
            text,
            re.IGNORECASE,
        )

        if bybit_filled_price_match:
            try:
                return TransactionParser.parse_ocr_number(
                    bybit_filled_price_match.group(1)
                )
            except InvalidOperation:
                logger.warning("Could not parse Bybit filled price.")

        executed_price_match = re.search(
            executed_price_re
            + r"\s*[:：]?\s*"
            + number_pattern
            + r"\s*(?:" + SUPPORTED_CURRENCIES + r")?"
            + r"(?=\s|$)",
            text,
            re.IGNORECASE,
        )

        if executed_price_match:
            try:
                return TransactionParser.parse_ocr_number(
                    executed_price_match.group(1)
                )
            except InvalidOperation:
                logger.warning("Could not parse executed price.")

        # 4. Fall back to order price
        order_price_match = re.search(
            order_price_re
            + r"\s*[:：]?\s*"
            + number_pattern
            + r"\s*(?:" + SUPPORTED_CURRENCIES + r")\b",
            text,
            re.IGNORECASE,
        )

        if not order_price_match:
            # EN notifications say "for 48,220 USDC"
            # Search notification price labels in all configured languages
            for_price_labels = [
                patterns["for_price"]
                for patterns in PARSER_PATTERNS.values()
            ]

            for_price_re = "(?:" + "|".join(for_price_labels) + ")"

            order_price_match = re.search(
                for_price_re
                + r"\s+"
                + number_pattern
                + r"\s*(?:" + SUPPORTED_CURRENCIES + r")\b",
                text,
                re.IGNORECASE,
            )

        if order_price_match:
            try:
                return TransactionParser.parse_ocr_number(
                    order_price_match.group(1)
                )
            except InvalidOperation:
                logger.warning("Could not parse order price.")

        return None

    # Validate parsed transaction fields and add warnings
    @staticmethod
    def validate_result(result: dict, language: str) -> dict:
        warnings = result["warnings"]

        if result["transaction_type"] is None:
            warnings.append(
                translate(language, "tx_type_ocr_parser_warning")
            )

        if result["symbol"] is None:
            warnings.append(
                translate(language, "symbol_ocr_parser_warning")
            )

        quantity = result["quantity"]
        unit_price = result["unit_price"]

        if quantity is None or quantity <= 0:
            warnings.append(
                translate(language, "invalid_quant_ocr_parser_warning")
            )

        if unit_price is None or unit_price <= 0:
            warnings.append(
                translate(language, "invalid_u_price_ocr_parser_warning")
            )

        if quantity is not None and unit_price is not None:
            if quantity > 0 and unit_price > 0:
                result["total_cost"] = quantity * unit_price
            else:
                warnings.append(
                    translate(
                        language,
                        "not_positive_ocr_parser_warning",
                    )
                )

        if result["total_cost"] is None:
            warnings.append(
                translate(language, "total_cost_ocr_parser_warning")
            )

        return result

    # ------------------------------------------------
    # -------------------- Parse ---------------------
    # ------------------------------------------------
    def parse(self, text: str, language: str = "en") -> dict:
        result = {
            "transaction_type": None,
            "symbol": None,
            "quantity": None,
            "unit_price": None,
            "total_cost": None,
            "warnings": [],
        }

        if not isinstance(text, str) or not text.strip():
            result["warnings"].append(
                translate(language, "tx_type_ocr_parser_warning")
            )
            result["warnings"].append(
                translate(language, "symbol_ocr_parser_warning")
            )
            result["warnings"].append(
                translate(language, "invalid_quant_ocr_parser_warning")
            )
            result["warnings"].append(
                translate(language, "invalid_u_price_ocr_parser_warning")
            )
            result["warnings"].append(
                translate(language, "total_cost_ocr_parser_warning")
            )
            return result

        normalized = self.normalize_ocr_text(text)

        # TYPE
        # Detect transaction type using all configured languages.
        result["transaction_type"] = self.detect_transaction_type(normalized)

        # SYMBOL
        # Detect the base asset from a pair such as BTC/USDC.
        result["symbol"] = self.detect_symbol(normalized)

        # Detect quantity using the extracted helper
        result["quantity"] = self.detect_quantity(normalized)

        # Detect unit price using the extracted helper
        result["unit_price"] = self.detect_unit_price(normalized)

        return self.validate_result(result, language)
