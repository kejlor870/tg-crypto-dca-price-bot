from __future__ import annotations

import logging
import re
from decimal import Decimal, InvalidOperation

from app.translations import translate

logger = logging.getLogger(__name__)

# Add new languages without duplicating the parsing logic
PARSER_PATTERNS = {
    "pl": {
        "buy": r"\b(?:kup|kupno|zakup)\b",
        "sell": r"\b(?:sprzedaj|sprzedaż|sprzedano)\b",
        "filled_status": r"\bwype[łt]nione\b",
        "order_amount": r"kwota\s+zlecenia",
        "filled_amount": r"wype[łt]nione",
        "fill_price": r"cena\s+wype[łt]nienia",
        "order_price": r"cena\s+zlecenia|cena\s+zlec\.",
        "executed_price": (
            r"cena\s+wype[łt]nienia"
            r"|w\s*cenie"
        ),
    },
    "en": {
        "buy": r"\b(?:buy|purchase)\b",
        "sell": r"\b(?:sell|sold)\b",
        "filled_status": r"\bfilled\b",
        "order_amount": r"order\s+amount",
        "filled_amount": r"filled",
        "fill_price": r"fill\s+price",
        "order_price": r"order\s+price",
        "executed_price": (
            r"fill\s+price|average\s+filled\s+price|quoted\s+price"
            r"|at\s+a\s+price\s+of"
        ),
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

    #------------------------------------------------
    # --- Parse ---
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

        # Collect the language-specific banner labels.
        order_amount_labels = [
            p["order_amount"] for p in PARSER_PATTERNS.values()
        ]
        filled_amount_labels = [
            p["filled_amount"] for p in PARSER_PATTERNS.values()
        ]
        fill_price_labels = [
            p["fill_price"] for p in PARSER_PATTERNS.values()
        ]
        order_price_labels = [
            p["order_price"] for p in PARSER_PATTERNS.values()
        ]

        order_amount_re = "(?:" + "|".join(order_amount_labels) + ")"
        filled_amount_re = "(?:" + "|".join(filled_amount_labels) + ")"
        fill_price_re = "(?:" + "|".join(fill_price_labels) + ")"
        order_price_re = "(?:" + "|".join(order_price_labels) + ")"

        # Standard banner:
        # Order amount (BTC) Filled (BTC) Fill price
        # 0.00100331 0.00100331 48,220
        #
        # Polish labels are supported by the same expression.
        banner_match = re.search(
            order_amount_re
            + r"[\s_]*(?:\([A-Z0-9]+\))?[\s_]*"
            + filled_amount_re
            + r"[\s_]*(?:\([A-Z0-9]+\))?[\s_]*"
            + fill_price_re
            + r"[\s_]*"
            + r"([\d.,]+)\s+([\d.,]+)\s+([\d ]+(?:[.,]\d+)?)",
            normalized,
            re.IGNORECASE,
        )

        logger.info(
            "Banner match: %r",
            banner_match.groups() if banner_match else None,
        )

        # First try the standard banner layout.
        if banner_match:
            try:
                # The second value is the executed quantity.
                result["quantity"] = self.parse_ocr_number(
                    banner_match.group(2)
                )
                result["unit_price"] = self.parse_ocr_number(
                    banner_match.group(3)
                )
            except InvalidOperation:
                logger.warning(
                    "Could not parse standard banner: %r",
                    banner_match.groups(),
                )

        # Fallback for OCR that splits the labels and values over lines.
        # Example:
        # Order amount Filled (STRK) Fill price
        # (STRK) 18.7951 0.04039
        # 18.7951
        if result["quantity"] is None or result["unit_price"] is None:
            header_match = re.search(
                order_amount_re
                + r"[\s\S]{0,150}?"
                + fill_price_re,
                normalized,
                re.IGNORECASE,
            )

            if header_match:
                banner_text = normalized[header_match.start():]

                values = re.findall(
                    r"(?<![\w])\d+(?:[.,]\d+)*(?![\w])",
                    banner_text,
                )

                # In the split layout, the quantity is repeated after
                # the executed price. Accept only the expected 3 values.
                if len(values) == 3:
                    try:
                        first = self.parse_ocr_number(values[0])
                        price = self.parse_ocr_number(values[1])
                        last = self.parse_ocr_number(values[2])

                        if (
                                first > 0
                                and price > 0
                                and first == last
                        ):
                            if result["quantity"] is None:
                                result["quantity"] = first
                            if result["unit_price"] is None:
                                result["unit_price"] = price

                            logger.info(
                                "Split banner parsed: quantity=%s, price=%s",
                                first,
                                price,
                            )
                    except InvalidOperation:
                        logger.warning(
                            "Could not parse split banner values: %r",
                            values,
                        )

        # Prefer the actually executed quantity in detail screens.
        # Search for Filled / Wypełnione with a number and asset.
        if result["quantity"] is None:
            filled_quantity_match = re.search(
                r"(?<![\w])"
                + filled_amount_re
                + r"\s+"
                + r"(\d+(?:[.,]\d+)*)"
                + r"\s+"
                + r"([A-Z][A-Z0-9]{1,11})"
                + r"\b",
                normalized,
                re.IGNORECASE,
            )

            if filled_quantity_match:
                try:
                    result["quantity"] = self.parse_ocr_number(
                        filled_quantity_match.group(1)
                    )
                except InvalidOperation:
                    logger.warning("Could not parse filled quantity.")

        # Fallback to the order amount, receiving amount or generic amount.
        if result["quantity"] is None:
            quantity_match = re.search(
                r"(?:"
                + order_amount_re
                + r"|Receiving|Receive|Amount|"
                + r"Kwota\s+zlecenia"
                + r")"
                + r"\s*(?:\([A-Z0-9]+\))?\s*[:：]?\s*"
                + r"(\d+(?:[.,]\d+)*)",
                normalized,
                re.IGNORECASE,
            )

            if not quantity_match:
                quantity_match = re.search(
                    r"\b(?:buy|purchase|kup|kupno|zakup|"
                    r"sell|sold|sprzedaj|sprzedaż|sprzedano)\b"
                    r"[\s\S]{0,80}?"
                    r"(\d+(?:[.,]\d+)*)",
                    normalized,
                    re.IGNORECASE,
                )

            if quantity_match:
                try:
                    result["quantity"] = self.parse_ocr_number(
                        quantity_match.group(1)
                    )
                except InvalidOperation:
                    logger.warning("Could not parse quantity.")

        # Prefer executed price labels, never an unrelated fee or total.
        if result["unit_price"] is None:
            executed_price_labels = [
                patterns["executed_price"]
                for patterns in PARSER_PATTERNS.values()
            ]
            executed_price_re = "(?:" + "|".join(executed_price_labels) + ")"

            number_pattern = r"(\d+(?:[.,]\d+)*(?:\s+\d{3})*)"

            executed_price_match = re.search(
                executed_price_re
                + r"\s*[:：]?\s*"
                + number_pattern
                + r"\s*(?:" + SUPPORTED_CURRENCIES + r")?"
                + r"(?=\s|$)",
                normalized,
                re.IGNORECASE,
            )

            if executed_price_match:
                try:
                    result["unit_price"] = self.parse_ocr_number(
                        executed_price_match.group(1)
                    )
                except InvalidOperation:
                    logger.warning("Could not parse executed price.")

        # Order price is a fallback only if the fill price is unavailable.
        if result["unit_price"] is None:
            order_price_match = re.search(
                order_price_re
                + r"\s*[:：]?\s*"
                + r"(\d+(?:[.,]\d+)*(?:\s+\d{3})*)"
                + r"\s*(?:" + SUPPORTED_CURRENCIES + r")\b",
                normalized,
                re.IGNORECASE,
            )

            if not order_price_match:
                # Some notifications say "for 48,220 USDC".
                order_price_match = re.search(
                    r"\bfor\s+"
                    + r"(\d+(?:[.,]\d+)*(?:\s+\d{3})*)"
                    + r"\s*(?:" + SUPPORTED_CURRENCIES + r")\b",
                    normalized,
                    re.IGNORECASE,
                )

            if order_price_match:
                try:
                    result["unit_price"] = self.parse_ocr_number(
                        order_price_match.group(1)
                    )
                except InvalidOperation:
                    logger.warning("Could not parse order price.")

        # Calculate quantity * unit price.
        if (
                result["quantity"] is not None
                and result["unit_price"] is not None
        ):
            if result["quantity"] > 0 and result["unit_price"] > 0:
                result["total_cost"] = (
                        result["quantity"] * result["unit_price"]
                )
            else:
                result["warnings"].append(
                    translate(
                        language,
                        "not_positive_ocr_parser_warning",
                    )
                )

        # Validate required fields.
        if result["transaction_type"] is None:
            result["warnings"].append(
                translate(language, "tx_type_ocr_parser_warning")
            )

        if result["symbol"] is None:
            result["warnings"].append(
                translate(language, "symbol_ocr_parser_warning")
            )

        if result["quantity"] is None or result["quantity"] <= 0:
            result["warnings"].append(
                translate(language, "invalid_quant_ocr_parser_warning")
            )

        if result["unit_price"] is None or result["unit_price"] <= 0:
            result["warnings"].append(
                translate(language, "invalid_u_price_ocr_parser_warning")
            )

        if result["total_cost"] is None:
            result["warnings"].append(
                translate(language, "total_cost_ocr_parser_warning")
            )

        return result
