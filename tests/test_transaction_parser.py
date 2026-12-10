from services.transaction_parser import TransactionParser

alert_sample_text = """
Zlecenie zrealizowane ~ 32 mint
nz Twoje zlecenie na kup 0,00100331 B
mm BTC/USDC w cenie 48 220 zostało
zrealizowane. / j
i A
"""

tx_details_sample_text = """
14:24\ wl >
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
Numer zlecenia 4174321519361110017
Wypełnij szczegóły
Kwota (BTC) Cena (USDC) Opłata (BTC)
0,00100331 48 220 -0,0000008
10.12.2026, 13:51:03
"""

sell_sample_text_pl = """
Zlecenie zrealizowane
Twoje zlecenie na sprzedaż 0,00100331 BTC/USDC
w cenie 48 220 zostało zrealizowane.
"""

banner_sample_text_pl = """
=== OCR RESULT ===
BTC/USDC Wypełnione
Zaaw.zl. Zakup 10.12, 13:51:03

Kwota zlecenia (BTC) Wypełnione (BTC) Cena wypełnienia
0,00100331 0,00100331 48 220
"""

alert_sample_text_en = """
Order filled
Your market order to buy 0.00100331 BTC for 48,220 USDC was filled.
"""

tx_details_sample_text_en = """
BTC/USDC Trade
Buy
Status Filled
Order type Limit
Order amount 0.00100331 BTC
Order price 48,220 USDC
Filled 0.00100331 BTC
Average filled price 48,220 USDC
Total 48.37960820 USDC
"""

sell_sample_text_en = """
Order filled
Your market order to sell 0.00100331 BTC for 48,220 USDC was filled.
"""

parser = TransactionParser()

samples = [
    ("Alert PL", alert_sample_text),
    ("TX details PL", tx_details_sample_text),
    ("Alert EN", alert_sample_text_en),
    ("TX details EN", tx_details_sample_text_en),
    ("Sell PL", sell_sample_text_pl),
    ("Sell EN", sell_sample_text_en),
    ("Banner PL", banner_sample_text_pl)
]

for name, text in samples:
    result = parser.parse(text)

    print(f"\n# {name}:")
    for key, value in result.items():
        print(f"{key}: {value}")


