from __future__ import annotations

from uuid import UUID

from telegram import InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes

from app.translations import translate


def main_menu_keyboard(language: str = "en") -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton(
                translate(language, "portfolio"),
                callback_data="portfolio"
            ),
            InlineKeyboardButton(
                translate(language, "history"),
                callback_data="history"
            )
        ],
        [
            InlineKeyboardButton(
                translate(language, "buy"),
                callback_data="buy"
            ),
            InlineKeyboardButton(
                translate(language, "sell"),
                callback_data="sell"
            )
        ],
        [
            InlineKeyboardButton(
                translate(language, "settings"),
                callback_data="settings"
            )
        ]
    ]

    return InlineKeyboardMarkup(keyboard)


def back_to_menu_keyboard(language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                translate(language, "main_menu"),
                callback_data="start",
            )
        ],
    ])


def fill_command_keyboard(cmd: str, language: str = "en", *, ai_btn: bool = False, token: str | None = None) -> InlineKeyboardMarkup:
    keyboard = [
        *(
            [[
                InlineKeyboardButton(
                    translate(language, "read_with_ai"),
                    callback_data=f"screenshot:ai:{token}",
                ),
            ]]
            if ai_btn
            else []
        ),
        [
            InlineKeyboardButton(
                translate(language, "main_menu"),
                callback_data="start",
            ),
            InlineKeyboardButton(
                translate(language, "fill_command", cmd=cmd),
                switch_inline_query_current_chat=f"/{cmd} "
            )
        ]
    ]

    return InlineKeyboardMarkup(keyboard)


def history_menu_keyboard(language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                translate(language, "last_10"),
                callback_data="history_last",
            )
        ],
        [
            InlineKeyboardButton(
                translate(language, "full_history"),
                callback_data="history_full",
            )
        ],
        [
            InlineKeyboardButton(
                translate(language, "main_menu"),
                callback_data="start",
            )
        ],
    ])


def history_back_keyboard(language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                translate(language, "back_history"),
                callback_data="history_back",
            )
        ],
        [
            InlineKeyboardButton(
                translate(language, "main_menu"),
                callback_data="start",
            )
        ],
    ])


def history_symbols_keyboard(context: ContextTypes.DEFAULT_TYPE, user_id: int, language: str = "en") -> InlineKeyboardMarkup | None:
    service = context.application.bot_data["transaction_service"]
    transactions = service.get_all_transactions(user_id)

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
            translate(language, "back_history"),
            callback_data="history_back",
        )
    ])

    buttons.append([
        InlineKeyboardButton(
            translate(language, "main_menu"),
            callback_data="start",
        )
    ])

    return InlineKeyboardMarkup(buttons)


def history_last_keyboard(language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                translate(language, "delete_last"),
                callback_data="history_delete_menu",
            )
        ],
        [
            InlineKeyboardButton(
                translate(language, "back_history"),
                callback_data="history_back",
            )
        ],
    ])


def history_transactions_keyboard(context: ContextTypes.DEFAULT_TYPE, user_id: int, language: str = "en") -> InlineKeyboardMarkup:
    service = context.application.bot_data["transaction_service"]
    transactions = service.get_all_transactions(user_id)[:10]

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
            translate(language, "back_history"),
            callback_data="history_back",
        )
    ])

    return InlineKeyboardMarkup(buttons)


def delete_confirmation_keyboard(transaction_id: UUID, language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                translate(language, "confirm_delete"),
                callback_data=f"confirm_delete:{transaction_id}",
            ),
            InlineKeyboardButton(
                translate(language, "cancel"),
                callback_data=f"cancel_delete:{transaction_id}",
            ),
        ]
    ])


def settings_menu_keyboard(language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                translate(language, "change_language"),
                callback_data="settings_language",
            )
        ],
        [
            InlineKeyboardButton(
                translate(language, "backup"),
                callback_data="settings_backup",
            )
        ],
        [
            InlineKeyboardButton(
                translate(language, "factory_reset"),
                callback_data="settings_reset",
            )
        ],
        [
            InlineKeyboardButton(
                translate(language, "main_menu"),
                callback_data="start",
            )
        ],
    ])


def language_menu_keyboard(language: str = "en") -> InlineKeyboardMarkup:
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
                translate(language, "back_settings"),
                callback_data="settings",
            )
        ],
    ])


def reset_confirmation_keyboard(language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                translate(language, "reset_confirm"),
                callback_data="confirm_reset",
            ),
        ],
        [
            InlineKeyboardButton(
                translate(language, "reset_cancel"),
                callback_data="cancel_reset",
            ),
        ],
    ])


# ---- Admin panel ----
def admin_keyboard(language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                translate(language, "stats"),
                callback_data="admin:stats",
            ),
        ],
        [
            InlineKeyboardButton(
                translate(language, "activity"),
                callback_data="admin:activity",
            ),
        ],
        [
            InlineKeyboardButton(
                translate(language, "backup_db"),
                callback_data="admin:backup_db",
            ),
        ],
        [
            InlineKeyboardButton(
                translate(language, "diagnostics"),
                callback_data="admin:diagnostics",
            ),
        ],
        [
            InlineKeyboardButton(
                translate(language, "main_menu"),
                callback_data="start",
            ),
        ],
    ])


def diagnostics_keyboard(language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                translate(language, "show_bot_errors"),
                callback_data="admin:errors:0",
            ),
        ],
        [
            InlineKeyboardButton(
                translate(language, "back_to_admin"),
                callback_data="admin:panel",
            ),
        ],
    ])


def errors_keyboard(language: str, page: int, total_pages: int) -> InlineKeyboardMarkup:
    keyboard = []
    navigation_row = []

    if page > 0:
        navigation_row.append(
            InlineKeyboardButton(
                "⬅️",
                callback_data=f"admin:errors:{page - 1}",
            )
        )

    if page + 1 < total_pages:
        navigation_row.append(
            InlineKeyboardButton(
                "➡️",
                callback_data=f"admin:errors:{page + 1}",
            )
        )

    if navigation_row:
        keyboard.append(navigation_row)

    keyboard.append([
        InlineKeyboardButton(
            translate(language, "back_to_diagnostics"),
            callback_data="admin:diagnostics",
        )
    ])

    return InlineKeyboardMarkup(keyboard)


# ---- OCR ----
def screenshot_confirmation_keyboard(token: str, language: str = "en", *, ai_btn: bool = False) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        *(
            [[
                InlineKeyboardButton(
                    translate(language, "read_with_ai"),
                    callback_data=f"screenshot:ai:{token}",
                ),
            ]]
            if ai_btn
            else []
        ),
        [
            InlineKeyboardButton(
                translate(language, "confirm"),
                callback_data=f"screenshot:accept:{token}",
            ),
            InlineKeyboardButton(
                translate(language, "reject"),
                callback_data=f"screenshot:reject:{token}",
            ),
        ],
    ])


# ---- AI OCR ----
def screenshot_ai_keyboard(token: str, language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                translate(language, "read_with_ai"),
                callback_data=f"screenshot:ai:{token}",
            ),
        ],
        [
            InlineKeyboardButton(
                translate(language, "main_menu"),
                callback_data="start",
            ),
        ],
    ])


def screenshot_ai_confirmation_keyboard(token: str, language: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                translate(language, "ai_accept"),
                callback_data=f"screenshot:accept:{token}",
            ),
            InlineKeyboardButton(
                translate(language, "ai_reject"),
                callback_data=f"screenshot:reject:{token}",
            ),
        ],
    ])

