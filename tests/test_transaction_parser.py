from decimal import Decimal
from services.transaction_parser import TransactionParser

alert_sample_text_pl = """
Zlecenie zrealizowane 32 mi
uz Twoje zlecenie na kup 0,00100331
mm BTC/USDC wcenie 48 220 zostat
zrealizowane. 4
"""

tx_details_sample_text_pl = """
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

sell_banner_sample_text_pl = """
STRK/USDC Wypetnione
Zaaw.zl. Sprzedaż 07.11, 19:48:29

Kwota zlecenia Wypełnione (STRK) Cena wypełnienia
(STRK) 18,7951 0,04039
18,7951
"""

buy_banner_sample_text_pl = """
STRK/USDC Wypetnione
Zaaw. Z|. Zakup 07.11, 19:47:40

Kwota zlecenia Wypełnione (STRK) Cena wypełnienia
(STRK) 10 0,04046
10
"""

tx_details_link_sample_text_pl = """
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

# ---- EN ----

alert_sample_text_en = """
----
"""

tx_details_sample_text_en = """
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

sell_banner_sample_text_en = """
STRK/USDC Filled
Advanced limit Sell 11/07, 19:48:29

Order amount (STRK) _ Filled (STRK) Fill price
18.7951 18.7951 0.04039
"""

buy_banner_sample_text_en = """
BTC/USDC Filled
Advanced limit Buy 12/10, 13:51:03

Order amount (BTC) Filled (BTC) Fill price
0.00100331 0.00100331 48,220
"""

tx_details_sell_sample_text_en = """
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

priority_price_sample = """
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


def _as_decimal(val):
    return val if isinstance(val, Decimal) else Decimal(str(val))


parser = TransactionParser()

samples = [
    ("Alert PL", alert_sample_text_pl),
    ("TX details PL", tx_details_sample_text_pl),
    ("Sell banner PL", sell_banner_sample_text_pl),
    ("Buy banner PL", buy_banner_sample_text_pl),
    ("TX details LINK PL", tx_details_link_sample_text_pl),
    ("TX details EN", tx_details_sample_text_en),
    ("Sell banner EN", sell_banner_sample_text_en),
    ("Buy banner EN", buy_banner_sample_text_en),
    ("Sell TX details EN", tx_details_sell_sample_text_en),
    ("Priority price EN", priority_price_sample)
]

for name, text in samples:
    result = parser.parse(text)

    print(f"\n# {name}:")
    for key, value in result.items():
        print(f"{key}: {value}")

    if name == "Priority price EN":
        assert result.get("transaction_type") == "BUY", f"Zły transaction_type: {result.get('transaction_type')}"
        assert result.get("symbol") == "BTC", f"Zły symbol: {result.get('symbol')}"
        assert _as_decimal(result["quantity"]) == Decimal("0.001"), f"Złe quantity: {result.get('quantity')}"
        assert _as_decimal(result["unit_price"]) == Decimal("48220"), (
            f"Złe unit_price (powinno być Fill price 48220, a nie Order price 49000): {result.get('unit_price')}"
        )
        assert _as_decimal(result["total_cost"]) == Decimal("48.22"), (
            f"Złe total_cost (powinno być 48.22 z ceny wypełnienia, a nie 49.00): {result.get('total_cost')}"
        )
        print("\n[OK] Priority price EN — asercje przeszły (Fill price ma priorytet nad Order price).")


text2 = "  Order amount\u00a0(BTC)  \r\n0.00100331  "
expected = (
    "Order amount (BTC)\n"
    "0.00100331"
)

assert parser.normalize_ocr_text(text2) == expected, "normalize_ocr_text nie zwrócił oczekiwanego wyniku"
print("\nEXCEPTED YES")