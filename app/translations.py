from __future__ import annotations

TRANSLATIONS = {
    "en": {
        "portfolio": "📊 Portfolio",
        "history": "📜 History",
        "buy": "➕ Buy",
        "sell": "➖ Sell",
        "settings": "⚙️ Settings",
        "main_menu": "🏠 Main menu",
        "fill_command": "✍️ Fill /{cmd}",
        "last_10": "🕒 Last 10 transactions",
        "full_history": "🪙 Full history by crypto",
        "back_history": "🔙 Back to history",
        "delete_last": "🗑 Delete last transaction",
        "confirm_delete": "🗑 Confirm delete",
        "cancel": "❌ Cancel",
        "change_language": "🌐 Change language",
        "backup": "📦 Backup",
        "factory_reset": "🗑️ Factory reset",
        "back_settings": "🔙 Back to settings",
        "choose_language": "🌐 Choose your language:",
        "choose_crypto": "🪙 Choose a cryptocurrency:",
        "choose_transaction": "🗑 Choose a transaction to delete",
    },
    "pl": {
        "portfolio": "📊 Portfolio",
        "history": "📜 Historia",
        "buy": "➕ Kup",
        "sell": "➖ Sprzedaj",
        "settings": "⚙️ Ustawienia",
        "main_menu": "🏠 Menu główne",
        "fill_command": "✍️ Wypełnij /{cmd}",
        "last_10": "🕒 Ostatnie 10 transakcji",
        "full_history": "🪙 Pełna historia według kryptowaluty",
        "back_history": "🔙 Powrót do historii",
        "delete_last": "🗑 Usuń ostatnią transakcję",
        "confirm_delete": "🗑 Potwierdź usunięcie",
        "cancel": "❌ Anuluj",
        "change_language": "🌐 Zmień język",
        "backup": "📦 Kopia zapasowa",
        "factory_reset": "🗑️ Reset do ustawień fabrycznych",
        "back_settings": "🔙 Powrót do ustawień",
        "choose_language": "🌐 Wybierz język:",
        "choose_crypto": "🪙 Wybierz kryptowalutę:",
        "choose_transaction": "🗑 Wybierz transakcję do usunięcia",
    },
}


def translate(language: str, key: str, **kwargs: str) -> str:
    translations = TRANSLATIONS.get(language, TRANSLATIONS["en"])

    text = translations.get(key, TRANSLATIONS["en"].get(key, key))

    return text.format(**kwargs)
