import re
from decimal import Decimal, InvalidOperation

from app.translations import translate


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
            r"Wypełnione\s*\([A-Z0-9]+\)\s*"
            r"Cena wypełnienia\s*"
            r"([\d.,]+)\s+([\d.,]+)\s+([\d ]+(?:[.,]\d+)?)",
            normalized,
            re.IGNORECASE,
        )

        if banner_match:
            quantity_text = banner_match.group(2).replace(",", ".")
            try:
                result["quantity"] = Decimal(quantity_text)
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
                    result["quantity"] = Decimal(
                        quantity_match.group(1).replace(",", ".")
                    )
                except InvalidOperation:
                    result["warnings"].append(
                        translate(language, 'quantity_ocr_parser_warning')
                    )

        # Banner format: price is the third value after the column headings
        if banner_match and result["unit_price"] is None:
            try:
                price_text = banner_match.group(3).replace(" ", "")
                price_text = price_text.replace(",", ".")
                result["unit_price"] = Decimal(price_text)

            except InvalidOperation:
                result["warnings"].append(
                    translate(language, 'unit_price_ocr_parser_warning')
                )

        # Prefer the executed price over the order's original price
        price_match = re.search(
            r"(?:Cena wypełnienia|Cena zlec\.|Cena zlecenia|Quoted price|"
            r"Average filled price|Order price|at a price of|for)"
            r"\s*[:：]?\s*"
            r"([\d ]+(?:[.,]\d+)?)\s*"
            r"(USDC|USDT|USD|EUR|CAD|PLN)\b",
            normalized,
            re.IGNORECASE,
        )

        if price_match:
            try:
                price_text = price_match.group(1).replace(" ", "")

                if "," in price_text and "." in price_text:
                    # Format e.g. 48,220.50
                    price_text = price_text.replace(",", "")
                elif "," in price_text:
                    # In this context 48,220 means 48220.
                    price_text = price_text.replace(",", "")

                result["unit_price"] = Decimal(price_text)

            except InvalidOperation:
                result["warnings"].append(
                    translate(language, 'unit_price_ocr_parser_warning')
                )

        # Fallback for notifications containing a trading pair and price
        # e.g. "BTC/USDC ... w cenie 48 220"
        if result["unit_price"] is None:
            price_match = re.search(
                r"\bw cenie\s+([\d ]+(?:[.,]\d+)?)\b",
                normalized,
                re.IGNORECASE,
            )

            if price_match:
                try:
                    price_text = price_match.group(1).replace(" ", "")

                    if "," in price_text and "." in price_text:
                        # Format e.g. 48,220.50
                        price_text = price_text.replace(",", "")
                    elif "," in price_text:
                        # In this context 48,220 means 48220.
                        price_text = price_text.replace(",", "")

                    result["unit_price"] = Decimal(price_text)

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
