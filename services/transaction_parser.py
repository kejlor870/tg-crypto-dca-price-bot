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
        "filled_amount": r"filled(?:\s+quantity|\s+amount)?",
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
        "for_price": r"for",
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
        order_amount_labels = [
            patterns["order_amount"]
            for patterns in PARSER_PATTERNS.values()
        ]

        filled_amount_labels = [
            patterns["filled_amount"]
            for patterns in PARSER_PATTERNS.values()
        ]

        fill_price_labels = [
            patterns["fill_price"]
            for patterns in PARSER_PATTERNS.values()
        ]

        order_amount_re = (
            r"(?:" + "|".join(order_amount_labels) + r")"
        )

        filled_amount_re = (
            r"(?:" + "|".join(filled_amount_labels) + r")"
        )

        fill_price_re = (
            r"(?:" + "|".join(fill_price_labels) + r")"
        )

        banner_pattern = (
            order_amount_re
            + r"[\s_]*(?:\([A-Z0-9]+\))?[\s_]*"
            + filled_amount_re
            + r"[\s_]*(?:\([A-Z0-9]+\))?[\s_]*"
            + fill_price_re
            + r"[\s_]*(?:\([A-Z0-9]+\))?"
            + r"\s*"
            + r"([\d.,]+)\s+([\d.,]+)\s+([\d ]+(?:[.,]\d+)?)"
        )

        banner_match = re.search(
            banner_pattern,
            text,
            re.IGNORECASE,
        )

        if banner_match:
            try:
                quantity = TransactionParser.parse_ocr_number(
                    banner_match.group(2)
                )
                unit_price = TransactionParser.parse_ocr_number(
                    banner_match.group(3)
                )

                if quantity > 0 and unit_price > 0:
                    return quantity, unit_price

            except InvalidOperation:
                logger.debug(
                    "Could not parse transaction banner values.",
                    exc_info=True,
                )

        header_pattern = (
            order_amount_re
            + r"[\s\S]{0,150}?"
            + fill_price_re
        )

        header_match = re.search(
            header_pattern,
            text,
            re.IGNORECASE,
        )

        if header_match:
            values = re.findall(
                r"\d+(?:[.,]\d+)*(?:\s+\d{3})*",
                text[header_match.end():],
            )

            if len(values) == 3:
                try:
                    first_value = TransactionParser.parse_ocr_number(
                        values[0]
                    )
                    unit_price = TransactionParser.parse_ocr_number(
                        values[1]
                    )
                    last_value = TransactionParser.parse_ocr_number(
                        values[2]
                    )

                    if (
                        first_value > 0
                        and unit_price > 0
                        and first_value == last_value
                    ):
                        return first_value, unit_price

                except InvalidOperation:
                    logger.debug(
                        "Could not parse split transaction banner values.",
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

        # Standard banner: quantity is the second value.
        banner_match = re.search(
            order_amount_re
            + r"[\s_]*(?:\([A-Z0-9]+\))?[\s_]*"
            + filled_amount_re
            + r"[\s_]*(?:\([A-Z0-9]+\))?[\s_]*"
            + fill_price_re
            + r"[\s_]*"
            + r"([\d.,]+)\s+([\d.,]+)\s+([\d ]+(?:[.,]\d+)?)",
            text,
            re.IGNORECASE,
        )

        if banner_match:
            try:
                quantity = TransactionParser.parse_ocr_number(
                    banner_match.group(2)
                )

                if quantity > 0:
                    return quantity
            except InvalidOperation:
                logger.warning("Could not parse banner quantity.")

        # Fallback for OCR that splits labels and values across lines.
        header_match = re.search(
            order_amount_re
            + r"[\s\S]{0,150}?"
            + fill_price_re,
            text,
            re.IGNORECASE,
        )

        if header_match:
            banner_text = text[header_match.start():]
            values = re.findall(
                r"(?<![\w])\d+(?:[.,]\d+)*(?![\w])",
                banner_text,
            )

            if len(values) == 3:
                try:
                    first = TransactionParser.parse_ocr_number(values[0])
                    price = TransactionParser.parse_ocr_number(values[1])
                    last = TransactionParser.parse_ocr_number(values[2])

                    if first > 0 and price > 0 and first == last:
                        return first

                except InvalidOperation:
                    logger.warning(
                        "Could not parse split banner values: %r",
                        values,
                    )

        # Prefer executed quantity on transaction detail screens.
        filled_quantity_match = re.search(
            r"(?<![\w])"
            + filled_amount_re
            + r"\s+"
            + r"(\d+(?:[.,]\d+)*)"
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
        order_amount_labels = [
            patterns["order_amount"]
            for patterns in PARSER_PATTERNS.values()
        ]
        filled_amount_labels = [
            patterns["filled_amount"]
            for patterns in PARSER_PATTERNS.values()
        ]
        fill_price_labels = [
            patterns["fill_price"]
            for patterns in PARSER_PATTERNS.values()
        ]
        order_price_labels = [
            patterns["order_price"]
            for patterns in PARSER_PATTERNS.values()
        ]
        executed_price_labels = [
            patterns["executed_price"]
            for patterns in PARSER_PATTERNS.values()
        ]

        order_amount_re = "(?:" + "|".join(order_amount_labels) + ")"
        filled_amount_re = "(?:" + "|".join(filled_amount_labels) + ")"
        fill_price_re = "(?:" + "|".join(fill_price_labels) + ")"
        order_price_re = "(?:" + "|".join(order_price_labels) + ")"
        executed_price_re = "(?:" + "|".join(executed_price_labels) + ")"

        # 1. Standard banner
        banner_match = re.search(
            order_amount_re
            + r"[\s_]*(?:\([A-Z0-9]+\))?[\s_]*"
            + filled_amount_re
            + r"[\s_]*(?:\([A-Z0-9]+\))?[\s_]*"
            + fill_price_re
            + r"[\s_]*"
            + r"([\d.,]+)\s+([\d.,]+)\s+([\d ]+(?:[.,]\d+)?)",
            text,
            re.IGNORECASE,
        )

        if banner_match:
            try:
                return TransactionParser.parse_ocr_number(
                    banner_match.group(3)
                )
            except InvalidOperation:
                logger.warning("Could not parse banner unit price.")

        else:
            # 2. Banner with OCR-separated labels and numeric values
            header_match = re.search(
                order_amount_re
                + r"[\s\S]{0,150}?"
                + fill_price_re,
                text,
                re.IGNORECASE,
            )

            if header_match:
                banner_text = text[header_match.start():]
                values = re.findall(
                    r"(?<![\w])\d+(?:[.,]\d+)*(?![\w])",
                    banner_text,
                )

                if len(values) == 3:
                    try:
                        first = TransactionParser.parse_ocr_number(values[0])
                        price = TransactionParser.parse_ocr_number(values[1])
                        last = TransactionParser.parse_ocr_number(values[2])

                        if first > 0 and price > 0 and first == last:
                            return price

                    except InvalidOperation:
                        logger.warning(
                            "Could not parse split banner price: %r",
                            values,
                        )

        # 3. Prefer executed/fill price labels
        number_pattern = r"(\d+(?:[.,]\d+)*(?:\s+\d{3})*)"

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
