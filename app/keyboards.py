from __future__ import annotations

from uuid import UUID

from telegram import InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes


def main_menu_keyboard() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("📊 Portfolio", callback_data="portfolio"),
            InlineKeyboardButton("📜 History", callback_data="history")
        ],
        [
            InlineKeyboardButton("➕ Buy", callback_data="buy"),
            InlineKeyboardButton("➖ Sell", callback_data="sell")
        ],
        [
            InlineKeyboardButton("⚙️ Settings", callback_data="settings")
        ]
    ]

    return InlineKeyboardMarkup(keyboard)


def fill_command_keyboard(cmd: str) -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton(
                text="🏠 Main menu",
                callback_data="start",
            ),
            InlineKeyboardButton(
                text=f"✍️ Fill /{cmd}",
                switch_inline_query_current_chat=f"/{cmd} "
            )
        ]
    ]

    return InlineKeyboardMarkup(keyboard)


def history_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🕒 Last 10 transactions",
                callback_data="history_last",
            )
        ],
        [
            InlineKeyboardButton(
                "🪙 Full history by crypto",
                callback_data="history_full",
            )
        ],
        [
            InlineKeyboardButton(
                "🏠 Main menu",
                callback_data="start",
            )
        ],
    ])


def history_back_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🔙 Back to history",
                callback_data="history_back",
            )
        ],
        [
            InlineKeyboardButton(
                "🏠 Main menu",
                callback_data="start",
            )
        ],
    ])


def history_symbols_keyboard(context: ContextTypes.DEFAULT_TYPE) -> InlineKeyboardMarkup | None:
    service = context.application.bot_data["transaction_service"]
    transactions = service.get_all_transactions()

    symbols = sorted({tx.symbol for tx in transactions})

    if not symbols:
        return None

    buttons = [
        [
            InlineKeyboardButton(
                f"🪙 {symbol}",
                callback_data=f"history_symbol:{symbol}",
            )
        ]
        for symbol in symbols
    ]

    buttons.append([
        InlineKeyboardButton(
            "🔙 Back to history",
            callback_data="history_back",
        )
    ])

    buttons.append([
        InlineKeyboardButton(
            "🏠 Main menu",
            callback_data="start",
        )
    ])

    return InlineKeyboardMarkup(buttons)


def history_last_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🗑 Delete last transaction",
                callback_data="history_delete_menu",
            )
        ],
        [
            InlineKeyboardButton(
                "🔙 Back to history",
                callback_data="history_back",
            )
        ],
    ])


def history_transactions_keyboard(context: ContextTypes.DEFAULT_TYPE) -> InlineKeyboardMarkup:
    service = context.application.bot_data["transaction_service"]
    transactions = service.get_all_transactions()[:10]

    buttons = []

    for tx in transactions:
        buttons.append([
            InlineKeyboardButton(
                f"🗑 {tx.symbol} · {tx.transaction_type.value}",
                callback_data=f"delete_tx:{tx.id}",
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            "🔙 Back to history",
            callback_data="history_back",
        )
    ])

    return InlineKeyboardMarkup(buttons)


def delete_confirmation_keyboard(transaction_id: UUID) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🗑 Confirm delete",
                callback_data=f"confirm_delete:{transaction_id}",
            ),
            InlineKeyboardButton(
                "❌ Cancel",
                callback_data=f"cancel_delete:{transaction_id}",
            ),
        ]
    ])


def settings_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🌐 Change language",
                callback_data="settings_language",
            )
        ],
        [
            InlineKeyboardButton(
                "📦 Backup",
                callback_data="settings_backup",
            )
        ],
        [
            InlineKeyboardButton(
                "🗑️ Factory reset",
                callback_data="settings_reset",
            )
        ],
        [
            InlineKeyboardButton(
                "🏠 Main menu",
                callback_data="start",
            )
        ],
    ])


def language_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🇬🇧 English",
                callback_data="language:en",
            ),
            InlineKeyboardButton(
                "🇵🇱 Polski",
                callback_data="language:pl",
            ),
        ],
        [
            InlineKeyboardButton(
                "🔙 Back to settings",
                callback_data="settings",
            )
        ],
    ])
