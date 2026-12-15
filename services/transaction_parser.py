import logging
import re
from decimal import Decimal, InvalidOperation

from app.translations import translate

logger = logging.getLogger(__name__)


def parse_ocr_number(value: str) -> Decimal:
    value = value.replace("\u00a0", " ")
    value = value.replace("\u202f", " ")
    value = value.replace(" ", "").strip()

    if "," in value and "." in value:
        # The last separator is the decimal separator.
        if value.rfind(",") > value.rfind("."):
            value = value.replace(".", "")
            value = value.replace(",", ".")
        else:
            value = value.replace(",", "")

    elif "," in value:
        integer_part, fractional_part = value.rsplit(",", 1)

        # A leading zero indicates a decimal quantity, e.g. 0,00100331.
        # Three trailing digits after a nonzero integer are treated
        # as a thousands separator, e.g. 48,220.
        if integer_part == "0" or len(fractional_part) != 3:
            value = integer_part + "." + fractional_part
        else:
            value = integer_part + fractional_part

    return Decimal(value)


class TransactionParser:

    # Method to extract possible transaction data from OCR text
    def parse(self, text: str, language: str = "en") -> dict:
        result = {
            "transaction_type": None,
            "symbol": None,
            "quantity": None,
            "unit_price": None,
            "total_cost": None,
            "warnings": [],
        }

        # Detect transaction type
        if re.search(
            r"\b(buy|purchase|kup|kupno|zakup)\b",
            text,
            re.IGNORECASE,
        ):
            result["transaction_type"] = "BUY"
        elif re.search(
            r"\b(sell|sold|sprzedaj|sprzedaż|sprzedano)\b",
            text,
            re.IGNORECASE,
        ):
            result["transaction_type"] = "SELL"

        # Detect symbol from a trading pair, e.g. BTC/USDC
        pair_match = re.search(
            r"\b([A-Z0-9]{2,12})\s*/\s*([A-Z0-9]{2,12})\b",
            text,
            re.IGNORECASE,
        )

        if pair_match:
            result["symbol"] = pair_match.group(1).upper()

        if result["symbol"] is None:
            symbol_match = re.search(
                r"\b\d+[.,]\d+\s+([A-Z0-9]{2,12})\b",
                text,
                re.IGNORECASE,
            )

            if symbol_match:
                result["symbol"] = symbol_match.group(1).upper()

        # Normalize decimal numbers:
        # "0,00100331" -> "0.00100331"
        # "48 220" -> "48220"
        normalized = text.replace("\u00a0", " ")
        normalized = normalized.replace("\u202f", " ")

        # Quantity from explicit labels
        # Column search (for banner format: values follow the column headings)
        banner_match = re.search(
            r"Kwota zlecenia\s*\([A-Z0-9]+\)\s*"
            r"Wype[łt]nione\s*\([A-Z0-9]+\)\s*"
            r"Cena wype[łt]nienia\s*"
            r"([\d.,]+)\s+([\d.,]+)\s+([\d ]+(?:[.,]\d+)?)",
            normalized,
            re.IGNORECASE,
        )

        logger.info(
            "Banner match: %r",
            banner_match.groups() if banner_match else None,
        )

        # Fallback for banners where OCR splits column labels and values
        # across multiple lines, e.g. STRK:
        # Kwota zlecenia Wypełnione (STRK) Cena wypełnienia
        # (STRK) 18,7951 0,04039
        # 18,7951
        if banner_match is None:
            header_match = re.search(
                r"Kwota\s+zlecenia[\s\S]{0,100}?"
                r"Cena\s+wype[łt]nienia",
                normalized,
                re.IGNORECASE,
        )

            if header_match:
                # Only inspect the text after the banner headings.
                banner_text = normalized[header_match.start():]

                values = re.findall(
                    r"(?<![\w])\d+(?:[.,]\d+)*(?![\w])",
                    banner_text,
                )

                # Expected OCR order in this layout:
                # quantity, executed price, repeated quantity.
                if len(values) == 3:
                    try:
                        first_value = parse_ocr_number(values[0])
                        price_value = parse_ocr_number(values[1])
                        last_value = parse_ocr_number(values[2])

                        if (
                            first_value > 0
                            and price_value > 0
                            and first_value == last_value
                        ):
                            result["quantity"] = first_value
                            result["unit_price"] = price_value

                            logger.info(
                                "Alternative banner parsed: quantity=%s, price=%s",
                                result["quantity"],
                                result["unit_price"],
                            )

                    except InvalidOperation:
                        logger.warning(
                            "Could not parse alternative banner values: %r",
                            values,
                        )

        if banner_match:
            quantity_text = banner_match.group(2)
            try:
                result["quantity"] = parse_ocr_number(quantity_text)
            except InvalidOperation:
                result["warnings"].append(
                    translate(language, 'quantity_ocr_parser_warning')
                )

        # Row search — use only if banner parsing did not find quantity
        if result["quantity"] is None:
            quantity_match = re.search(
                r"(?:Kwota zlecenia|Wypełnione|Receiving|Amount)"
                r"\s*[:：]?\s*"
                r"(\d+(?:[.,]\d+)*)\s*"
                r"([A-Z0-9]{2,12})?",
                normalized,
                re.IGNORECASE,
            )

            if not quantity_match:
                # Fallback for notifications such as:
                # "buy 0,00100331 BTC/USDC"
                quantity_match = re.search(
                    r"\b(?:buy|purchase|kup|kupno|zakup|sell|sold|"
                    r"sprzedaj|sprzedaż|sprzedano)\b"
                    r"[\s\S]{0,80}?"
                    r"(\d+[.,]\d+|\d+)",
                    normalized,
                    re.IGNORECASE,
                )

            if quantity_match:
                try:
                    result["quantity"] = parse_ocr_number(
                        quantity_match.group(1)
                    )
                except InvalidOperation:
                    result["warnings"].append(
                        translate(language, 'quantity_ocr_parser_warning')
                    )

        # Banner format: price is the third value after the column headings
        if banner_match and result["unit_price"] is None:
            try:
                price_text = banner_match.group(3)
                result["unit_price"] = parse_ocr_number(price_text)

            except InvalidOperation:
                result["warnings"].append(
                    translate(language, 'unit_price_ocr_parser_warning')
                )

        # Search for the executed price first, but never overwrite a price
        # already extracted from the banner.
        if result["unit_price"] is None:
            number_pattern = r"(\d+(?:[.,]\d+)*(?:\s+\d{3})*)"

            executed_price_match = re.search(
                r"(?:Cena\s+wype[łt]nienia|Average filled price|"
                r"Quoted price|at a price of|w cenie)"
                r"\s*[:：]?\s*"
                + number_pattern
                + r"\s*(?:USDC|USDT|USD|EUR|CAD|PLN)?"
                  r"(?=\s|$)",
                normalized,
                re.IGNORECASE,
            )

            if executed_price_match:
                try:
                    result["unit_price"] = parse_ocr_number(
                        executed_price_match.group(1)
                    )
                except InvalidOperation:
                    result["warnings"].append(
                        translate(language, 'unit_price_ocr_parser_warning')
                    )

        # Fallback to the order price only if the executed price was not found.
        if result["unit_price"] is None:
            order_price_match = re.search(
                r"(?:Cena\s+zlec\.|Cena\s+zlecenia|Order price|for)"
                r"\s*[:：]?\s*"
                + r"(\d+(?:[.,]\d+)*(?:\s+\d{3})*)"
                + r"\s*(?:USDC|USDT|USD|EUR|CAD|PLN)\b",
                normalized,
                re.IGNORECASE,
            )

            if order_price_match:
                try:
                    result["unit_price"] = parse_ocr_number(
                        order_price_match.group(1)
                    )
                except InvalidOperation:
                    result["warnings"].append(
                        translate(language, 'unit_price_ocr_parser_warning')
                    )

        # Calculate total cost when quantity and unit price are available
        if result["quantity"] is not None and result["unit_price"] is not None:
            if result["quantity"] > 0 and result["unit_price"] > 0:
                result["total_cost"] = (
                        result["quantity"] * result["unit_price"]
                )
            else:
                result["warnings"].append(
                    translate(language, 'not_positive_ocr_parser_warning')
                )

        # Validate required fields
        if result["transaction_type"] is None:
            result["warnings"].append(
                translate(language, 'tx_type_ocr_parser_warning')
            )

        if result["symbol"] is None:
            result["warnings"].append(
                translate(language, 'symbol_ocr_parser_warning')
            )

        if result["quantity"] is None or result["quantity"] <= 0:
            result["warnings"].append(
                translate(language, 'invalid_quant_ocr_parser_warning')
            )

        if result["unit_price"] is None or result["unit_price"] <= 0:
            result["warnings"].append(
                translate(language, 'invalid_u_price_ocr_parser_warning')
            )

        if result["total_cost"] is None:
            result["warnings"].append(
                translate(language, 'total_cost_ocr_parser_warning')
            )

        return result
