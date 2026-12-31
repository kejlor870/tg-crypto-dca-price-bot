from __future__ import annotations

import asyncio
import logging
import sqlite3
import time
from datetime import datetime, timezone
from decimal import InvalidOperation, Decimal
from html import escape
from io import BytesIO
from uuid import UUID, uuid4

import httpx
from google.genai.errors import ServerError, ClientError
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, Message
from telegram.error import BadRequest
from telegram.ext import ContextTypes

from app.keyboards import main_menu_keyboard, fill_command_keyboard, history_menu_keyboard, history_back_keyboard, \
    history_symbols_keyboard, history_transactions_keyboard, delete_confirmation_keyboard, history_last_keyboard, \
    settings_menu_keyboard, language_menu_keyboard, reset_confirmation_keyboard, admin_keyboard, diagnostics_keyboard, \
    errors_keyboard, screenshot_confirmation_keyboard, screenshot_ai_keyboard, screenshot_ai_confirmation_keyboard, \
    back_to_menu_keyboard
from app.translations import translate
from models.portfolio import Portfolio
from models.transaction import Transaction
from services.export_service import export_transactions_csv
from services.logging_service import LoggingService

logger = logging.getLogger(__name__)


# --------------------- START ---------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user is None:
        return

    # Allow commands only in private chats
    if update.effective_chat is None or update.effective_chat.type != "private":
        if update.message:
            await update.message.reply_text(
                "Please use this bot in a private chat."
            )
        return

    # Access for users with ID in .env
    # allowed_user_id = context.application.bot_data["telegram_user_id"]
    #
    # if update.effective_user.id != allowed_user_id:
    #     if update.message:
    #         await update.message.reply_text("Access denied.")
    #     elif update.callback_query:
    #         await update.callback_query.answer("Access denied.", show_alert=True)
    #     return

    # Translate & activity purpose
    db = context.application.bot_data["database"]
    # - User activity reg
    db.register_user_activity(update.effective_user.id, is_start=True)
    # - User language fetch
    language = db.get_language(update.effective_user.id)

    lines = [
        f"{translate(language, 'welcome_title')}",
        f"{translate(language, 'welcome_description')}",
        "",
        f"{translate(language, 'quick_actions')}",
        f"➕ /buy BTC 0.05 92000 - {translate(language, 'buy_example')}",
        f"➖ /sell BTC 0.02 98000 - {translate(language, 'sell_example')}",
        f"📊 /portfolio - {translate(language, 'portfolio_example')}",
        f"📜 /history - {translate(language, 'history_example')}",
        f"⚙️ /settings - {translate(language, 'settings_example')}",
        "",
        f"{translate(language, 'start_instruction')}"
    ]

    text = "\n".join(lines).rstrip()
    markup = main_menu_keyboard(language)

    if update.message:
        await update.message.reply_text(text, parse_mode="HTML", reply_markup=markup)

    elif update.callback_query and isinstance(update.callback_query.message, Message):
        await update.callback_query.message.reply_text(text, parse_mode="HTML", reply_markup=markup)


# Returns portfolio message text
def get_portfolio_messages(context: ContextTypes.DEFAULT_TYPE, user_id: int, language: str = "en") -> str:
    services = context.application.bot_data["transaction_service"]
    portfolios = services.get_all_portfolios(user_id)

    active_portfolios = [
        portfolio
        for portfolio in portfolios
        if portfolio.quantity > 0
    ]

    if not active_portfolios:
        return translate(language, "portfolio_empty")

    lines = [f"{translate(language, 'portfolio_title')}", "──────────────────", ""]

    total_invested = Decimal("0")

    for portfolio in active_portfolios:
        symbol_esc = escape(portfolio.symbol)
        total_invested += portfolio.total_cost

        lines.append(f"<b>{symbol_esc}</b>")
        lines.append(f"├ {translate(language, 'holdings')} <code>{portfolio.quantity} {symbol_esc}</code>")
        lines.append(
            f"├ {translate(language, 'average_price')} <code>{portfolio.average_buy_price:,.4f} USDC</code>"
        )
        lines.append(f"└ {translate(language, 'total_cost')} <code>{portfolio.total_cost:,.2f} USDC</code>")
        lines.append("")

    lines.append("──────────────────")
    lines.append(f"{translate(language, 'total_invested')} <code>{total_invested:,.2f} USDC</code>")

    return "\n".join(lines).rstrip()


# Returns history message text
def get_history_message(context: ContextTypes.DEFAULT_TYPE, user_id: int, language: str = "en") -> str:
    service = context.application.bot_data["transaction_service"]
    transactions = service.get_all_transactions(user_id)

    if not transactions:
        return translate(language, "history_empty")

    lines = [f"{translate(language, 'history_title')}", ""]

    for transaction in transactions[:10]:
        emoji = (
            "🟢"
            if transaction.transaction_type.value == "BUY"
            else "🔴"
        )

        # Transaction symbol supporting <, > and other special html chars
        symbol_esc = escape(transaction.symbol)

        lines.append(
            f"{emoji} <b>{symbol_esc}</b> "
            f"· {transaction.transaction_type.value}"
        )
        lines.append(f"| <i>{transaction.created_at.strftime('%Y-%m-%d %H:%M')}</i>")
        lines.append(f"| {translate(language, 'quantity_label')} <code>{transaction.quantity} {symbol_esc}</code>")
        lines.append(f"| {translate(language, 'price_per_unit')} <code>{transaction.price} USDC</code>")
        lines.append(
            f"| {translate(language, 'transaction_value')} {(transaction.quantity * transaction.price):,.2f} USDC")
        lines.append("")

    message = "\n".join(lines).rstrip()

    if len(transactions) > 10:
        message += translate(language, 'showing_recent_transactions')

    return message


# Sub menus for every coin
def get_symbol_history_message(context: ContextTypes.DEFAULT_TYPE, user_id: int, symbol: str,
                               language: str = "en") -> str:
    service = context.application.bot_data["transaction_service"]
    transactions = [
        tx
        for tx in service.get_all_transactions(user_id)
        if tx.symbol == symbol
    ]

    if not transactions:
        return translate(
            language,
            'no_transactions_for_coin',
            symbol=escape(symbol)
        )

    portfolio = service.get_portfolio(user_id, symbol)
    holdings = portfolio.quantity if portfolio is not None else Decimal("0")

    lines = [
        f"{translate(language, 'full_history_for_coin', symbol=escape(symbol))}",
        f"{translate(language, 'remaining_holdings', holdings=holdings, symbol=escape(symbol))}",
        ""
    ]

    for tx in transactions:
        emoji = (
            "🟢"
            if tx.transaction_type.value == "BUY"
            else "🔴"
        )

        # Transaction symbol supporting <, > and other special html chars
        symbol_esc = escape(tx.symbol)

        lines.append(
            f"{emoji} <b>{symbol_esc}</b> "
            f"· {tx.transaction_type.value}"
        )
        lines.append(f"| <i>{tx.created_at.strftime('%Y-%m-%d %H:%M')}</i>")
        lines.append(f"| {translate(language, 'quantity_label')} <code>{tx.quantity} {symbol_esc}</code>")
        lines.append(f"| {translate(language, 'price_per_unit')} <code>{tx.price} USDC</code>")
        lines.append(f"| {translate(language, 'transaction_value')} {(tx.quantity * tx.price):,.2f} USDC")
        lines.append("")

    return "\n".join(lines).rstrip()


# Show transaction to delete details
def get_delete_confirmation_message(context: ContextTypes.DEFAULT_TYPE, user_id: int, transaction_id: UUID,
                                    language: str = "en") -> str | None:
    service = context.application.bot_data["transaction_service"]

    transaction = next(
        (
            tx for tx in service.get_all_transactions(user_id)
            if tx.id == transaction_id
        ),
        None,
    )

    if transaction is None:
        return None

    symbol = escape(transaction.symbol)
    emoji = "🟢" if transaction.transaction_type.value == "BUY" else "🔴"

    return (
        f"{translate(language, 'delete_transaction_question')}"
        f"{emoji} <b>{transaction.transaction_type.value} · {symbol}</b>\n"
        f"{translate(language, 'date_label')} <i>{transaction.created_at.strftime('%Y-%m-%d %H:%M')}</i>\n"
        f"{translate(language, 'quantity_label')} <code>{transaction.quantity} {symbol}</code>\n"
        f"{translate(language, 'price_label')} <code>{transaction.price:,.4f} USDC</code>\n"
        f"{translate(language, 'value_label')} <code>{transaction.value:,.2f} USDC</code>\n\n"
        f"{translate(language, 'delete_irreversible')}"
    )


# Show transaction saved message with details
def get_transaction_saved_message(transaction: Transaction, portfolio: Portfolio, language: str = "en") -> str:
    if transaction is None:
        logger.exception("transaction cannot be None provided to get_transaction_saved_message()")
        raise ValueError("transaction cannot be None")

    action = (
        translate(language, 'action_bought')
        if transaction.transaction_type.value == 'BUY'
        else translate(language, 'action_sold')
    )
    symbol_esc = escape(transaction.symbol)
    transaction_type = transaction.transaction_type.value
    transaction_quantity = str(transaction.quantity)
    icon = "🟢" if transaction_type == "BUY" else "🔴"

    lines = [
        f"{translate(language, 'transaction_saved', transaction_type=transaction_type, symbol_esc=symbol_esc)}\n",
        f"• {translate(language, 'type_label')} {icon} {transaction.transaction_type.value}",
        f"• {action}: {translate(language, 'tx_quantity_for', tx_quantity=transaction_quantity, symbol_esc=symbol_esc)}"
        f" {transaction.price} USDC",
        f"• {translate(language, 'total_label')} {transaction.value:,} USDC",
        "",
        f"{translate(language, 'actual_portfolio', symbol_esc=symbol_esc)}",
        f"• {translate(language, 'quantity_label')} {portfolio.quantity} {symbol_esc}",
        f"• {translate(language, 'average_buy_price')} {portfolio.average_buy_price:,.4f} USDC",
        f"• {translate(language, 'total_cost')} {portfolio.total_cost:,.2f} USDC",
    ]

    message = "\n".join(lines)

    return message


# -----------------------------------------------------------------
# --------------------- MENU BUTTONS HANDLERS ---------------------
# -----------------------------------------------------------------
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query

    if query is None or update.effective_user is None:
        return

    # Allow commands only in private chats
    if update.effective_chat is None or update.effective_chat.type != "private":
        await query.answer(
            "Please use this bot in a private chat.",
            show_alert=True,
        )
        return

    # Access for users with ID in .env
    # allowed_user_id = context.application.bot_data["telegram_user_id"]
    #
    # if update.effective_user.id != allowed_user_id:
    #     await query.answer("Access denied.", show_alert=True)
    #     return

    user_id = update.effective_user.id

    # Translate & activity purpose
    db = context.application.bot_data["database"]
    # - User activity reg
    if query.data != "start":
        db.register_user_activity(user_id)
    # - User language fetch
    language = db.get_language(user_id)

    # ------------------------------------------------------------------
    # -------- Admin callbacks must be authorized independently --------
    # ------------------------------------------------------------------
    if query.data and query.data.startswith("admin:"):
        admin_id = context.application.bot_data["telegram_user_id"]

        if user_id != admin_id:
            await query.answer("Access denied.", show_alert=True)
            return

        await query.answer()
        reply_markup = admin_keyboard(language)

        # ---- Statistics overview ----
        if query.data == "admin:stats":
            admin_id = context.application.bot_data["telegram_user_id"]
            stats = db.get_user_statistics(admin_ids=(admin_id,))

            message = (
                f"{translate(language, 'statistics_title')}"
                f"{translate(language, 'total_users_label', total_users=stats['total_users'])}"
                f"{translate(language, 'users_w_future_label', users_used_future=stats['users_used_feature'])}"
                f"{translate(language, 'active_today_label', active_today_users=stats['active_today'])}"
                f"{translate(language, 'new_users_today_label', new_today=stats['new_today'])}"
            )

        # ---- Users activity chart ----
        elif query.data == "admin:activity":
            admin_id = context.application.bot_data["telegram_user_id"]
            daily_activity = db.get_daily_activity(days=7, admin_ids=(admin_id,))

            chart_service = context.application.bot_data["activity_chart_service"]
            chart_bytes = await chart_service.generate_chart(daily_activity)

            if query.message:
                try:
                    await query.edit_message_media(
                        media=InputMediaPhoto(
                            media=BytesIO(chart_bytes),
                            caption=(
                                f"{translate(language, 'user_activity_title')}"
                                f"{translate(language, 'user_activity_desc')}"
                            ),
                            parse_mode="HTML"
                        ),
                        reply_markup=admin_keyboard(language),
                    )
                except BadRequest as exc:
                    if "Message is not modified" not in str(exc):
                        raise

            return

        # ---- Database backup ----
        elif query.data == "admin:backup_db":
            backup_service = context.application.bot_data["backup_service"]
            backup_path = None

            try:
                backup_path = backup_service.create_backup()

                if isinstance(query.message, Message):
                    with backup_path.open("rb") as backup_file:
                        await query.message.reply_document(
                            document=backup_file,
                            filename=f"crypto_tg_bot_backup_{time.strftime('%Y%m%d_%H%M%S')}.db",
                            caption=translate(language, 'db_backup_label'),
                        )

            except Exception:
                logger.exception("Failed to create or send database backup")

                await query.message.reply_text(
                    translate(language, 'db_backup_error')
                )

            finally:
                if backup_path is not None:
                    backup_path.unlink(missing_ok=True)

            return

        # ---- System diagnostics ----
        elif query.data == "admin:diagnostics":
            integrity = db.run_integrity_check()
            diagnostics = db.get_database_diagnostics()

            # Database file size
            size_bytes = diagnostics["database_size_bytes"]
            size_mb = size_bytes / (1024 * 1024)

            # Last activity time parse from ISO
            raw_last_activity = diagnostics['last_activity']

            if not raw_last_activity:
                last_activity_str = "-"
            else:
                dt = (
                    raw_last_activity
                    if isinstance(raw_last_activity, datetime)
                    else datetime.fromisoformat(str(raw_last_activity))
                )

                if dt.tzinfo is not None:
                    dt_utc = dt.astimezone(timezone.utc)
                    last_activity_str = f"{dt_utc.strftime('%Y-%m-%d %H:%M:%S')} UTC"

                else:
                    last_activity_str = dt.strftime("%Y-%m-%d %H:%M:%S")

            # DB integrity status
            integrity_status = (
                "✅ OK"
                if integrity["status"] == "ok"
                else "❌ ERROR"
            )

            lines = [translate(language, 'diagnostics_title')]

            lines.append(translate(language, 'db_integrity_label', integrity_status=integrity_status))
            lines.append(translate(language, 'registered_users_label', total_users=diagnostics['total_users']))
            lines.append(
                translate(language, 'total_transactions_label', total_transactions=diagnostics['total_transactions']))
            lines.append(translate(language, 'db_size_label', size_mb=f"{size_mb:.2f}"))
            lines.append(translate(language, 'last_activ_label', last_activity=escape(last_activity_str)))

            if integrity["status"] != "ok":
                lines.append(translate(language, 'integrity_details_title'))
                lines.append(f"<code>{escape(integrity['message'])}</code>")

            message = "\n".join(lines)
            reply_markup = diagnostics_keyboard(language)

        # - ---- System diagnostics - display bot log errors ----
        elif query.data.startswith("admin:errors:"):
            message = f"<b>{escape(translate(language, 'bot_errors_title'))}</b>\n\n"

            try:
                page = int(query.data.rsplit(":", 1)[1])

                if page < 0:
                    raise ValueError("Page cannot be negative")

            except ValueError:
                message += translate(language, "no_bot_errors")
                reply_markup = diagnostics_keyboard(language)

            else:
                logging_service = LoggingService()
                errors, total_pages = logging_service.get_errors_page(page, page_size=1)

                if not errors:
                    message += translate(language, "no_bot_errors")
                    reply_markup = diagnostics_keyboard(language)

                else:
                    # Limit the length of the raw entry
                    error_text = errors[0]
                    truncated = len(error_text) > 2500
                    error_text = error_text[:2500]

                    message += f"<pre>{escape(error_text)}</pre>"

                    if truncated:
                        message += f"\n\n{translate(language, 'log_truncated')}"

                    message += f"\n\n{translate(language, 'page_label', page=str(page + 1), total_pages=str(total_pages))}"
                    reply_markup = errors_keyboard(language, page, total_pages)

        # ---- Return to main Admin Panel ----
        elif query.data == "admin:panel":
            message = (
                f"{translate(language, 'admin_title')}"
                f"{translate(language, 'admin_example')}"
            )
            reply_markup = admin_keyboard(language)

        else:
            message = "Unknown admin option."

        if query.message and isinstance(query.message, Message):
            if query.message.photo:
                await query.message.delete()

                await query.message.chat.send_message(
                    text=message,
                    parse_mode="HTML",
                    reply_markup=reply_markup,
                )
            else:
                try:
                    await query.edit_message_text(
                        text=message,
                        parse_mode="HTML",
                        reply_markup=reply_markup,
                    )
                except BadRequest as exc:
                    if "Message is not modified" not in str(exc):
                        raise

        return

    # ----------------------------------------------------
    # -------- SCREENSHOT TRANSACTION CONFIRMATION -------
    # ----------------------------------------------------
    if query.data and query.data.startswith("screenshot:"):
        parts = query.data.split(":")
        # screenshot:accept/reject:token

        if len(parts) != 3 or parts[1] not in ("accept", "reject", "ai"):
            await query.answer(
                translate(language, 'invalid_confirm_label'),
                show_alert=True,
            )
            return

        action = parts[1]  # accept / reject / ai
        token = parts[2]  # Token of image transaction (like ID)

        pending = context.user_data.get("pending_screenshot_transaction")

        # Reject expired or already processed buttons
        if pending is None or pending.get("token") != token:
            await query.answer(
                translate(language, 'confirm_expired_warning'),
                show_alert=True,
            )
            return

        # ---- ANALYZE TRANSACTION WITH AI ----
        if action == "ai":
            ai_extractor = context.application.bot_data.get("gemini_extractor")  # Optional access
            ai_limiter = context.application.bot_data["gemini_rate_limiter"]     # Required access

            ocr_text = pending.get("ocr_text", "")

            # No extractor/apikey -> show AI is unavailable
            if ai_extractor is None:
                await query.answer(
                    translate(language, "ai_unavailable"),
                    show_alert=True,
                )
                return

            # AI could not recognize transaction data
            if not ocr_text.strip():
                await query.answer(
                    translate(language, "ai_recognition_error"),
                    show_alert=True,
                )
                return

            # Ignore repeated clicks for an already processed token
            done_key = "gemini_done_token"
            if context.user_data.get(done_key) == token:
                await query.answer()
                return

            # Prevent repeated clicks while this request is running
            processing_key = "gemini_processing_token"

            # Show tg alert that AI is working when repeated clicks
            if context.user_data.get(processing_key) is not None:
                await query.answer(
                    translate(language, "ai_working"),
                    show_alert=True,
                )
                return

            # Lock processing key on actual tx token
            context.user_data[processing_key] = token

            # Rate limiting request per user
            try:
                await ai_limiter.cleanup()  # Clean up expired records
                limit_result = await ai_limiter.acquire(user_id)

            except Exception:
                # Release the lock if the rate limiter fail
                if context.user_data.get(processing_key) == token:
                    context.user_data.pop(processing_key, None)

                logger.exception(
                    "Gemini rate limiter failed for user %s",
                    user_id,
                )

                await query.answer(
                    translate(language, "ai_server_error"),
                    show_alert=True,
                )
                return

            # The rate limiter rejected the request
            if not limit_result.allowed:
                # Release the lock because AI request will not be made
                if context.user_data.get(processing_key) == token:
                    context.user_data.pop(processing_key, None)

                await query.answer(
                    translate(language, "ai_rate_limit", retry_after=limit_result.retry_after_seconds),
                    show_alert=True,
                )
                return

            try:
                # Show the processing status in the tg alert
                await query.answer(
                    translate(language, "ai_working")
                )
                # Show the processing status in the message itself
                if query.message:
                    await query.edit_message_text(
                        text=translate(language, "ai_working"),
                    )

                # -- Ask AI for JSON type (dict here) result --
                ai_result = await asyncio.to_thread(
                    ai_extractor.extract,
                    ocr_text,
                )

                # Mark token as done after AI response
                context.user_data[done_key] = token

                ai_type = ai_result["transaction_type"]
                ai_symbol = ai_result["symbol"]
                ai_quantity = ai_result["quantity"]
                ai_price = ai_result["unit_price"]
                ai_total = ai_result["total_cost"]

                # Check whether AI recognized any useful transaction data
                has_recognized_data = (
                    bool(ai_symbol.strip())
                    or (
                        isinstance(ai_quantity, Decimal)
                        and ai_quantity > 0
                    )
                    or (
                        isinstance(ai_price, Decimal)
                        and ai_price > 0
                    )
                )

                # Show a recognition error only if AI found no data at all
                if ai_type == "NONE" and not has_recognized_data:
                    if query.message:
                        await query.edit_message_text(
                            text=translate(language, "ai_recognition_error"),
                            reply_markup=back_to_menu_keyboard(language),
                        )
                    return

                ai_valid = (
                    ai_type in ("BUY", "SELL")
                    and bool(ai_symbol)
                    and isinstance(ai_quantity, Decimal)
                    and ai_quantity > 0
                    and isinstance(ai_price, Decimal)
                    and ai_price > 0
                    and isinstance(ai_total, Decimal)
                    and ai_total > 0
                )

                # Build a command template using all recognized values
                command_type = (
                    "buy" if ai_type == "BUY"
                    else "sell" if ai_type == "SELL"
                    else None
                )

                command_symbol = (
                    ai_symbol if ai_symbol
                    else "<SYMBOL>"
                )

                command_quantity = (
                    str(ai_quantity)
                    if isinstance(ai_quantity, Decimal) and ai_quantity > 0
                    else f"<{translate(language, 'quantity_placeholder')}>"
                )

                command_price = (
                    str(ai_price)
                    if isinstance(ai_price, Decimal) and ai_price > 0
                    else f"<{translate(language, 'price_placeholder')}>"
                )

                command = (
                    f"{command_type} {command_symbol} "
                    f"{command_quantity} {command_price}"
                    if command_type
                    else None
                )

                lines = [
                    translate(language, "ai_result_title"),
                    "",
                    f"{translate(language, 'tx_type_label')} "
                    f"<b>{escape(ai_type) if ai_type in ('BUY', 'SELL') else translate(language, 'tx_not_recognized_label')}</b>",
                    f"Symbol: <b>{escape(ai_symbol) if ai_symbol else translate(language, 'tx_not_recognized_label')}</b>",
                    f"{translate(language, 'quantity_label')} "
                    f"<b>{ai_quantity if ai_quantity is not None else translate(language, 'tx_not_recognized_label')}</b>",
                    f"{translate(language, 'tx_unit_price_label')} "
                    f"<b>{ai_price if ai_price is not None else translate(language, 'tx_not_recognized_label')}</b>",
                    f"{translate(language, 'value_label')} "
                    f"<b>{f'{ai_total:,.6f}' if ai_total is not None else translate(language, 'tx_not_recognized_label')}</b>",
                    "",
                    # Statement for valid and invalid data to check
                    (
                        translate(language, "ai_confirm_label")
                        if ai_valid
                        else translate(language, "ai_missing_fields")
                    ),
                    # Statement for fill command if tx_type exists
                    *(
                        [
                            "",
                            translate(language, "ai_fill_command_hint"),
                            f"<pre>/{escape(command)}  </pre>",
                            f"\n{'^' * len(command)}",
                        ]
                        if command and not ai_valid
                        else []
                    ),
                ]

                message = "\n".join(lines)

                # Preserve the OCR text and token for the confirmation
                #   and update tx details
                pending.update({
                    "transaction_type": ai_type,
                    "symbol": ai_symbol,
                    "quantity": ai_quantity,
                    "unit_price": ai_price,
                    "total_cost": ai_total,
                })

                if query.message:
                    await query.edit_message_text(
                        text=message,
                        parse_mode="HTML",
                        reply_markup=(
                            screenshot_ai_confirmation_keyboard(token, language)
                            if ai_valid
                            else (
                                fill_command_keyboard(command, language, ai_btn=False)
                                if command
                                else back_to_menu_keyboard(language)
                            )
                        ),
                    )

            # ServerError exceptions response messages
            except ServerError as exc:
                status_code = (
                    getattr(exc, "code", None)
                    or getattr(exc, "status_code", None)
                )

                logger.exception(
                    "Gemini server error %s for user %s",
                    status_code,
                    user_id,
                )

                message_key = {
                    500: "ai_server_error",
                    502: "ai_server_error",
                    503: "ai_high_demand",
                    504: "ai_timeout",
                }.get(status_code, "ai_server_error")

                if query.message:
                    await query.edit_message_text(
                        text=translate(language, message_key),
                        reply_markup=screenshot_ai_keyboard(token, language),
                    )

            # ClientError exceptions response messages
            except ClientError as exc:
                status_code = (
                    getattr(exc, "code", None)
                    or getattr(exc, "status_code", None)
                )

                if status_code in (401, 403):
                    logger.error(
                        "Gemini rejected the API key for user %s: HTTP %s, response: %s",
                        user_id,
                        status_code,
                        exc,
                    )

                    message_key = "ai_unavailable"
                    can_retry = False

                else:
                    logger.warning(
                        "Gemini client error %s for user %s: %s",
                        status_code,
                        user_id,
                        exc,
                    )

                    message_key = {
                        400: "ai_recognition_error",
                        404: "ai_model_error",
                        429: "ai_high_demand",
                    }.get(status_code, "ai_recognition_error")

                    can_retry = status_code != 404

                if query.message:
                    await query.edit_message_text(
                        text=translate(language, message_key),
                        reply_markup=(
                            screenshot_ai_keyboard(token, language)
                            if can_retry
                            else back_to_menu_keyboard(language)
                        )
                    )

            # Timeout AI response error
            except httpx.TimeoutException:
                logger.warning(
                    "Gemini request timed out for user %s",
                    user_id,
                )

                if query.message:
                    await query.edit_message_text(
                        text=translate(language, "ai_timeout"),
                        reply_markup=screenshot_ai_keyboard(token, language),
                    )

            # Other AI errors
            except Exception:
                logger.exception(
                    "Gemini transaction extraction failed for user %s",
                    user_id,
                )

                if query.message:
                    await query.edit_message_text(
                        text=translate(language, "ai_recognition_error"),
                        reply_markup=back_to_menu_keyboard(language)
                    )

            finally:
                if context.user_data.get(processing_key) == token:
                    context.user_data.pop(processing_key, None)

            return

        # ---- REJECT TRANSACTION ----
        if action == "reject":
            context.user_data.pop(
                "pending_screenshot_transaction",
                None,
            )

            await query.answer()

            if query.message:
                message = translate(language, 'transaction_rejected')

                await query.edit_message_text(
                    text=message,
                    parse_mode="HTML",
                    reply_markup=main_menu_keyboard(language)
                )

            return

        # ---- ACCEPT TRANSACTION ----
        # Remove the pending item before saving to prevent
        #   the same confirmation from being processed twice
        context.user_data.pop(
            "pending_screenshot_transaction",
            None,
        )

        service = context.application.bot_data["transaction_service"]

        try:
            # -- BUY --
            if pending["transaction_type"] == "BUY":
                transaction = service.add_buy(
                    user_id,
                    pending["symbol"],
                    pending["quantity"],
                    pending["unit_price"],
                )

            # -- SELL --
            elif pending["transaction_type"] == "SELL":
                transaction = service.add_sell(
                    user_id,
                    pending["symbol"],
                    pending["quantity"],
                    pending["unit_price"],
                )

            # -- INCORRECT TYPE --
            else:
                raise ValueError("Invalid transaction type.")

            portfolio = service.get_portfolio(user_id, transaction.symbol)

        except (ValueError, sqlite3.Error) as exc:
            logger.exception(
                "Could not save screenshot transaction for user %s",
                user_id,
            )

            # Restore pending data so the user can retry
            #   or reject the transaction
            context.user_data["pending_screenshot_transaction"] = pending

            await query.answer(
                translate(language, 'transaction_not_save'),
                show_alert=True,
            )

            return

        message = get_transaction_saved_message(
            transaction=transaction,
            portfolio=portfolio,
            language=language,
        )

        await query.answer()

        if query.message:
            await query.edit_message_text(
                text=message,
                parse_mode="HTML",
                reply_markup=main_menu_keyboard(language),
            )

        return

    # ----------------------------------------------------
    # --------------- NORMAL BTNs HANDLING ---------------
    # ----------------------------------------------------

    await query.answer()
    reply_markup = main_menu_keyboard(language)

    # --------------------------
    # ---- PORTFOLIO BUTTON ----
    if query.data == "portfolio":
        message = get_portfolio_messages(context, user_id, language)

    # ---- HISTORY MENU BUTTON ----
    elif query.data == "history":
        message = (
            f"{translate(language, 'history_title')}\n\n"
            f"{translate(language, 'choose_history')}"
        )

        # Last 10 transactions or specified coin all transactions
        reply_markup = history_menu_keyboard(language)

    # ---- HISTORY LAST 10 BUTTONS ----
    elif query.data == "history_last":
        message = get_history_message(context, user_id, language)
        reply_markup = history_last_keyboard(language)

    # ---- HISTORY BTNs FOR ALL COINS ----
    elif query.data == "history_full":
        keyboard = history_symbols_keyboard(context, user_id, language)

        if keyboard is None:
            message = translate(language, "history_empty")
            reply_markup = history_back_keyboard(language)

        else:
            message = translate(language, "choose_crypto")
            reply_markup = keyboard

    # ---- FULL HISTORY FOR SPECIFIED COIN ----
    elif query.data.startswith("history_symbol:"):
        symbol = query.data.split(":", 1)[1]

        message = get_symbol_history_message(context, user_id, symbol, language)
        reply_markup = history_back_keyboard(language)

    # ---- SENDs NEW MESSAGE WITH HISTORY MENU ----
    elif query.data == "history_back":
        message = (
            f"{translate(language, 'history_title')}\n\n"
            f"{translate(language, 'choose_history')}"
        )

        # Last 10 transactions or specified coin all transactions
        reply_markup = history_menu_keyboard(language)

    # ---- BUY & SELL BUTTON ----
    elif query.data in ("buy", "sell"):
        cmd = query.data  # buy or sell

        emoji = (
            "➕"
            if cmd == "buy"
            else "➖"
        )

        action = translate(language, 'tx_bought') if cmd == 'buy' else translate(language, 'tx_sold')

        lines = [f"{translate(language, 'place_order', emoji=emoji, cmd=cmd.upper())}", ""]

        lines.append(f"{translate(language, 'use_format', cmd=cmd)}")
        lines.append("")
        lines.append(f"{translate(language, 'example_label', cmd=cmd)}")
        lines.append(f"{translate(language, 'bought_explanation', action=action)}")

        message = "\n".join(lines).rstrip()

        # Add new buttons to fill command or exit to main menu
        reply_markup = fill_command_keyboard(cmd, language)

    # ---- Last 10 txs DELETE MENU ----
    elif query.data == "history_delete_menu":
        service = context.application.bot_data["transaction_service"]
        transactions = service.get_all_transactions(user_id)

        if not transactions:
            message = translate(language, "history_empty")
            reply_markup = history_last_keyboard(language)
        else:
            message = translate(language, "delete_choose")
            reply_markup = history_transactions_keyboard(context, user_id, language)

    # ---- ASK FOR DELETE CONFIRMATION ----
    elif query.data.startswith("delete_tx:"):
        transaction_id = UUID(query.data.split(":", 1)[1])

        message = get_delete_confirmation_message(
            context,
            user_id,
            transaction_id,
            language,
        )

        if message is None:
            message = translate(language, 'transaction_not_found')
            reply_markup = history_transactions_keyboard(context, user_id, language)
        else:
            reply_markup = delete_confirmation_keyboard(transaction_id, language)

    # ---- CONFIRM DELETE ----
    elif query.data.startswith("confirm_delete:"):
        transaction_id = UUID(query.data.split(":", 1)[1])
        service = context.application.bot_data["transaction_service"]

        try:
            deleted = service.delete_transaction(user_id, transaction_id)

            if deleted:
                message = (
                        f"{translate(language, 'transaction_deleted')}\n\n"
                        + get_history_message(context, user_id, language)
                )
                reply_markup = history_transactions_keyboard(context, user_id, language)
            else:
                message = translate(language, 'transaction_not_found')
                reply_markup = history_transactions_keyboard(context, user_id, language)

        except ValueError as exc:
            message = (
                f"{translate(language, 'transaction_cannot_delete')}\n\n"
                f"{escape(str(exc))}\n\n"
                f"{translate(language, 'history_unchanged')}"
            )
            reply_markup = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        f"{translate(language, 'back_recent_history')}",
                        callback_data=f"cancel_delete:{transaction_id}",
                    )
                ]
            ])

        except sqlite3.Error:
            logger.exception("Database error while deleting transaction")
            message = (
                f"{translate(language, 'database_error')}\n\n"
                f"{translate(language, 'transaction_delete_failed')}"
            )
            reply_markup = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        f"{translate(language, 'back_recent_history')}",
                        callback_data=f"cancel_delete:{transaction_id}",
                    )
                ]
            ])

    # ---- CANCEL DELETE ----
    elif query.data.startswith("cancel_delete:"):
        message = get_history_message(context, user_id, language)
        reply_markup = history_transactions_keyboard(context, user_id, language)

    # ---- SETTINGS MENU ----
    elif query.data == "settings":
        message = translate(language, "settings_title")
        reply_markup = settings_menu_keyboard(language)

    # ---- LANGUAGE MENU SETTINGS ----
    elif query.data == "settings_language":

        current_language_name = (
            "Polski 🇵🇱" if language == "pl" else "English 🇬🇧"
        )

        message = (
            f"{translate(language, 'language_title')}\n\n"
            f"{translate(language, 'current_language', curr_language=current_language_name)}\n\n"
        )

        reply_markup = language_menu_keyboard(language)

    # ---- LANGUAGE SELECTION in SETTINGS----
    elif query.data in ("language:pl", "language:en"):
        language = query.data.split(":", 1)[1]
        db = context.application.bot_data["database"]

        try:
            db.set_language(update.effective_user.id, language)

            if language == "pl":
                message = (
                    "✅ <b>Zapisano język: Polski 🇵🇱</b>\n\n"
                )
            elif language == "en":
                message = (
                    "✅ <b>Language saved: English 🇬🇧</b>\n\n"
                )

            reply_markup = language_menu_keyboard(language)

        except sqlite3.Error:
            logger.exception("Could not save language setting")
            message = translate(language, "language_save_error")
            reply_markup = language_menu_keyboard(language)

    # ---- BACKUP in SETTINGS ----
    elif query.data == "settings_backup":
        # -- Cooldown between backups --
        cooldown = 10  # s
        now = time.monotonic()

        last_export = context.user_data.get("last_csv_export", 0)
        elapsed = now - last_export

        if elapsed < cooldown:
            remaining = int(cooldown - elapsed) + 1

            await query.answer(
                f"Please wait {remaining}s before exporting again.",
                show_alert=True,
            )
            return

        context.user_data["last_csv_export"] = now

        # Fetch numer of transaction to prevent generation empty CSV
        services = context.application.bot_data["transaction_service"]

        all_transactions_count = len(services.get_all_transactions(user_id))

        if all_transactions_count <= 0:
            message = translate(language, "backup_empty")  # "❌📦 No data to export.\nAdd the first transaction first."

            reply_markup = fill_command_keyboard("buy", language)

            try:
                await query.edit_message_text(
                    text=message,
                    parse_mode="HTML",
                    reply_markup=reply_markup
                )
            except BadRequest as exc:
                if "Message is not modified" not in str(exc):
                    raise
            return

        # -- Generate and send CSV --
        try:
            csv_data = export_transactions_csv(services, user_id)

            filename = "transaction_history.csv"
            caption = translate(language, 'backup_export')  # "📦 Transaction history export"

            # Main menu button
            reply_markup = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        translate(language, "main_menu"),
                        callback_data="start",
                    )
                ],
            ])

            if query.message and isinstance(query.message, Message):
                await query.message.reply_document(
                    document=BytesIO(csv_data),
                    filename=filename,
                    caption=caption,
                    reply_markup=reply_markup,
                )
            return

        except (sqlite3.Error, ValueError):
            logger.exception("Could not export transaction history")
            context.user_data.pop("last_csv_export", None)
            message = translate(language, 'backup_error')  # "❌ Could not export transaction history."

    # ---- FACTORY RESET: ASK FOR CONFIRMATION ----
    elif query.data == "settings_reset":
        message = translate(language, "reset_warning")

        reply_markup = reset_confirmation_keyboard(language)

    # ---- FACTORY RESET: CONFIRM ----
    elif query.data == "confirm_reset":
        service = context.application.bot_data["transaction_service"]

        try:
            deleted_count = service.reset_user_data(user_id)

            if deleted_count:
                message = translate(language, "reset_success", count=deleted_count)
            else:
                message = translate(language, "reset_success_empty")

            reply_markup = settings_menu_keyboard(language)

        except sqlite3.Error:
            logger.exception("Could not reset user data")
            message = translate(language, "reset_error")
            reply_markup = settings_menu_keyboard(language)

    # ---- FACTORY RESET: CANCEL ----
    elif query.data == "cancel_reset":
        message = translate(language, "settings_title")
        reply_markup = settings_menu_keyboard(language)

    elif query.data == "start":
        await start(update, context)
        return

    else:
        messages = {
            "who": "Bot created by me.",
        }

        message = messages.get(query.data, translate(language, 'unknown_option'))

    if query.message:
        if (
                query.data in (
                "history_last",
                "history_full",
                "history_back",
                "history_delete_menu",
                "settings",
                "settings_language",
                "language:pl",
                "language:en",
                "settings_reset",
                "confirm_reset",
                "cancel_reset",
        )
                or query.data.startswith("history_symbol:")
                or query.data.startswith("delete_tx:")
                or query.data.startswith("confirm_delete:")
                or query.data.startswith("cancel_delete:")
        ):
            # ---- Edit message ----
            try:
                await query.edit_message_text(
                    text=message,
                    parse_mode="HTML",
                    reply_markup=reply_markup
                )
            except BadRequest as exc:
                if "Message is not modified" not in str(exc):
                    raise

        else:
            # ---- Sends NEW message ----
            await query.message.reply_text(message, parse_mode="HTML", reply_markup=reply_markup)


# --------------------- MENU BUTTONS HANDLERS ---------------------
async def buy_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _handle_transaction_command(update, context, "BUY")


async def sell_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _handle_transaction_command(update, context, "SELL")


async def _handle_transaction_command(update: Update, context: ContextTypes.DEFAULT_TYPE, operation: str) -> None:
    if update.effective_user is None or update.message is None:
        return

    # Allow commands only in private chats
    if update.effective_chat is None or update.effective_chat.type != "private":
        await update.message.reply_text(
            "Please use this bot in a private chat."
        )
        return

    # Access for users with ID in .env
    # allowed_user_id = context.application.bot_data["telegram_user_id"]
    #
    # if update.effective_user.id != allowed_user_id:
    #     await update.message.reply_text("Access denied.")
    #     return

    user_id = update.effective_user.id

    # Translation & activity purpose
    db = context.application.bot_data["database"]
    # - User activity
    db.register_user_activity(user_id)
    # - Translation
    language = db.get_language(user_id)

    operation = operation.upper()

    if operation not in ("BUY", "SELL"):
        await update.message.reply_text(
            translate(language, 'unknown_transaction_type')
        )
        return

    # Add new buttons to fill or exit to main menu
    reply_markup = fill_command_keyboard(operation.lower(), language)

    if len(context.args) != 3:
        action = translate(language, 'tx_bought') if operation.lower() == 'buy' else translate(language, 'tx_sold')

        await update.message.reply_text(
            f"{translate(language, 'invalid_command_format', operation=operation.lower())}\n\n"
            f"{translate(language, 'use_format', cmd=operation.lower())}\n\n"
            f"{translate(language, 'example_label', cmd=operation.lower())}\n"
            f"{translate(language, 'bought_explanation', action=action)}",
            parse_mode="HTML",
            reply_markup=reply_markup
        )
        return

    symbol, quantity_text, price_text = context.args

    if not symbol.strip():
        await update.message.reply_text(
            f"{translate(language, 'symbol_empty')}",
            reply_markup=reply_markup
        )
        return

    try:
        quantity = Decimal(quantity_text.replace(",", "."))
        price = Decimal(price_text.replace(",", "."))
    except (InvalidOperation, ValueError):
        await update.message.reply_text(
            f"{translate(language, 'invalid_numbers')}",
            reply_markup=reply_markup
        )
        return

    if not quantity.is_finite() or not price.is_finite():
        await update.message.reply_text(
            f"{translate(language, 'finite_numbers')}",
            reply_markup=reply_markup
        )
        return

    if quantity <= 0 or price <= 0:
        await update.message.reply_text(
            f"{translate(language, 'greater_than_zero')}",
            reply_markup=reply_markup
        )
        return

    service = context.application.bot_data["transaction_service"]

    try:
        if operation == "BUY":
            transaction = service.add_buy(user_id, symbol, quantity, price)
        elif operation == "SELL":
            transaction = service.add_sell(user_id, symbol, quantity, price)
        else:
            raise ValueError(f"Unsupported operation: {operation}")

    except (ValueError, TypeError) as exc:
        await update.message.reply_text(
            f"{translate(language, 'transaction_not_saved', exc=str(exc))}",
            reply_markup=reply_markup
        )
        return

    except sqlite3.Error:
        logger.exception("Database error while saving transaction")
        await update.message.reply_text(
            f"{translate(language, 'database_error')} {translate(language, 'database_save_error')}",
            reply_markup=reply_markup
        )
        return

    portfolio = service.get_portfolio(user_id, symbol)

    message = get_transaction_saved_message(
        transaction=transaction,
        portfolio=portfolio,
        language=language,
    )

    # action = translate(language, 'action_bought') if transaction.transaction_type.value == 'BUY' else translate(language, 'action_sold')
    # symbol_esc = escape(transaction.symbol)
    # transaction_type = transaction.transaction_type.value
    # transaction_quantity = transaction.quantity

    await update.message.reply_text(
        message,
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(language)
    )


# Handle messages with @bot_name before /buy and /sell
async def handle_inline_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user is None or update.message is None:
        return

    # Allow commands only in private chats
    if update.effective_chat is None or update.effective_chat.type != "private":
        await update.message.reply_text(
            "Please use this bot in a private chat."
        )
        return

    text = update.message.text.strip()
    bot_username = f"@{context.bot.username}"

    # Checking if message starts with @bot_name
    if text.lower().startswith(bot_username.lower()):
        clean_text = text[len(bot_username):].strip()  # leaves only "/buy ..."
        parts = clean_text.split()

        if not parts:
            return

        command = parts[0].lower()
        context.args = parts[1:]

        if command == "/buy":
            await _handle_transaction_command(update, context, "BUY")
        elif command == "/sell":
            await _handle_transaction_command(update, context, "SELL")


async def portfolio_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user is None or update.message is None:
        return

    # Allow commands only in private chats
    if update.effective_chat is None or update.effective_chat.type != "private":
        await update.message.reply_text(
            "Please use this bot in a private chat."
        )
        return

    # Access for users with ID in .env
    # allowed_user_id = context.application.bot_data["telegram_user_id"]
    #
    # if update.effective_user.id != allowed_user_id:
    #     await update.message.reply_text("Access denied.")
    #     return

    user_id = update.effective_user.id

    # Translation & activity purpose
    db = context.application.bot_data["database"]
    db.register_user_activity(user_id)
    language = db.get_language(user_id)

    message = get_portfolio_messages(context, user_id, language)

    await update.message.reply_text(message, parse_mode="HTML", reply_markup=main_menu_keyboard(language))


async def history_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user is None or update.message is None:
        return

    # Allow commands only in private chats
    if update.effective_chat is None or update.effective_chat.type != "private":
        await update.message.reply_text(
            "Please use this bot in a private chat."
        )
        return

    # Access for users with ID in .env
    # allowed_user_id = context.application.bot_data["telegram_user_id"]
    #
    # if update.effective_user.id != allowed_user_id:
    #     await update.message.reply_text("Access denied.")
    #     return

    # Translation & activity purpose
    db = context.application.bot_data["database"]
    db.register_user_activity(update.effective_user.id)
    language = db.get_language(update.effective_user.id)

    message = (
        f"{translate(language, 'history_title')}\n\n"
        f"{translate(language, 'choose_history')}"
    )

    await update.message.reply_text(message, parse_mode="HTML", reply_markup=history_menu_keyboard(language))


async def settings_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user is None or update.message is None:
        return

    # Allow commands only in private chats
    if update.effective_chat is None or update.effective_chat.type != "private":
        await update.message.reply_text(
            "Please use this bot in a private chat."
        )
        return

    # Access for users with ID in .env
    # allowed_user_id = context.application.bot_data["telegram_user_id"]
    #
    # if update.effective_user.id != allowed_user_id:
    #     await update.message.reply_text("Access denied.")
    #     return

    # Translation & activity purpose
    db = context.application.bot_data["database"]
    db.register_user_activity(update.effective_user.id)
    language = db.get_language(update.effective_user.id)

    message = translate(language, "settings_title")
    reply_markup = settings_menu_keyboard(language)

    await update.message.reply_text(message, parse_mode="HTML", reply_markup=reply_markup)


async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user is None:
        return

    # Admin panel available only in private chats
    if (
            update.effective_chat is None
            or update.effective_chat.type != "private"
    ):
        if update.message:
            await update.message.reply_text(
                "Please use this bot in a private chat."
            )
        return

    # Translation purpose
    db = context.application.bot_data["database"]
    language = db.get_language(update.effective_user.id)

    # Verify administrator ID
    admin_id = context.application.bot_data["telegram_user_id"]

    if update.effective_user.id != admin_id:
        if update.message:
            await update.message.reply_text("Access denied.")
        return

    await update.message.reply_text(
        f"{translate(language, 'admin_title')}"  # "🔐 <b>Admin panel</b>\n\n"
        f"{translate(language, 'admin_example')}",  # "Select an administrative option."
        parse_mode="HTML",
        reply_markup=admin_keyboard(language),
    )


# Handler for image fetch and process
async def handle_screenshot(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    user = update.effective_user

    if message is None or user is None:
        return

    # Accept screenshots only in private chats
    if update.effective_chat is None or update.effective_chat.type != "private":
        await message.reply_text("Please send transaction screenshots in a private chat.")
        return

    if not message.photo:
        await message.reply_text("Please send an image.")
        return

    # Translation purpose
    db = context.application.bot_data["database"]
    language = db.get_language(update.effective_user.id)

    await message.reply_text(
        translate(language, 'ocr_working_label')
    )
    try:
        # Download the largest available version of the photo
        photo = message.photo[-1]
        telegram_file = await context.bot.get_file(photo.file_id)
        image_data = bytes(await telegram_file.download_as_bytearray())

        ocr_service = context.application.bot_data["ocr_service"]
        transaction_parser = context.application.bot_data["transaction_parser"]

        # OCR is synchronous so run it in a worker thread
        text = await asyncio.to_thread(
            ocr_service.extract_text,
            image_data,
        )

        logger.info("OCR raw text: %r", text)

        if not text or not text.strip():
            await message.reply_text(
                text=translate(language, 'empty_text_warning'),
                reply_markup=main_menu_keyboard(language),
            )
            return

        result = transaction_parser.parse(text, language=language)

        # Check whether OCR recognized any useful transaction data
        has_transaction_data = any((
            result["transaction_type"] in ("BUY", "SELL"),
            bool(result["symbol"]),
            result["quantity"] is not None,
            result["unit_price"] is not None,
            result["total_cost"] is not None,
        ))

        if not has_transaction_data:
            token = uuid4().hex[:8]
            context.user_data["pending_screenshot_transaction"] = {
                "token": token,
                "ocr_text": text,
                "transaction_type": "",
                "symbol": "",
                "quantity": None,
                "unit_price": None,
                "total_cost": None,
            }

            # Ask for AI OCR or Main menu
            await message.reply_text(
                translate(language, "empty_tx_data_warning"),
                reply_markup=screenshot_ai_keyboard(token, language),
            )

            return

    except (ValueError, FileNotFoundError) as exc:
        logger.warning(
            "Could not process transaction screenshot: %s",
            exc,
        )
        await message.reply_text(
            translate(language, 'process_img_warning')
        )
        return

    except Exception:
        logger.exception(
            "Unexpected error while processing transaction screenshot"
        )
        await message.reply_text(
            translate(language, 'reading_img_error')
        )
        return

    # Get data from result object
    transaction_type = result["transaction_type"]
    symbol = result["symbol"]
    quantity = result["quantity"]
    unit_price = result["unit_price"]
    total_cost = result["total_cost"]
    warnings = result["warnings"]

    # --- Data is not valid show message with recognized text
    valid = (
            transaction_type in ("BUY", "SELL")
            and isinstance(symbol, str)
            and bool(symbol)
            and isinstance(quantity, Decimal)
            and quantity > 0
            and isinstance(unit_price, Decimal)
            and unit_price > 0
            and isinstance(total_cost, Decimal)
            and total_cost > 0
            and not warnings
    )

    if not valid:
        lines = [
            f"{translate(language, 'reliably_identity_title')}",
            "",
            f"{translate(language, 'check_label')}",
            f"{translate(language, 'tx_type_label')} <b>{transaction_type or translate(language, 'tx_not_recognized_label')}</b>",
            f"Symbol: <b>{escape(symbol) if symbol else translate(language, 'tx_not_recognized_label')}</b>",
            f"{translate(language, 'quantity_label')} <b>{quantity if quantity is not None else translate(language, 'tx_not_recognized_label')}</b>",
            f"{translate(language, 'tx_unit_price_label')} <b>{unit_price if unit_price is not None else translate(language, 'tx_not_recognized_label')}</b>",
            f"{translate(language, 'value_label')} <b>{f'{total_cost:,.6f}' if total_cost is not None else translate(language, 'tx_not_recognized_label')}</b>",
        ]

        if warnings:
            lines.extend([
                "",
                translate(language, 'warnings_label')
            ])
            lines.extend(f"- {warning}" for warning in warnings)

        # Build a command template using all recognized values
        # Transaction type
        command_type = (
            "buy" if transaction_type == "BUY"
            else "sell" if transaction_type == "SELL"
            else "buy"
        )

        # TX Symbol
        command_symbol = (
            symbol if isinstance(symbol, str) and symbol
            else "<SYMBOL>"
        )

        # TX Quantity
        command_quantity = (
            str(quantity) if isinstance(quantity, Decimal) and quantity > 0
            else f"<{translate(language, 'quantity_placeholder')}>"
        )

        # TX unit price
        command_price = (
            str(unit_price) if isinstance(unit_price, Decimal) and unit_price > 0
            else f"<{translate(language, 'price_placeholder')}>"
        )

        command = (
            f"{command_type} {command_symbol} {command_quantity} {command_price}"
        )

        lines.extend([
            "",
            translate(language, 'tx_not_saved_warning'),
            translate(language, 'ocr_retry_hint_info'),
            f"<pre>/{escape(command)}  </pre>",
            f"\n{'^' * len(command)}",
        ])

        message_content = "\n".join(lines)

        # For AI parsing
        token = uuid4().hex[:8]
        context.user_data["pending_screenshot_transaction"] = {
            "token": token,
            "ocr_text": text,
            "transaction_type": transaction_type,
            "symbol": symbol,
            "quantity": quantity,
            "unit_price": unit_price,
            "total_cost": total_cost,
        }

        await message.reply_text(
            message_content,
            parse_mode="HTML",
            reply_markup=fill_command_keyboard(command, language, ai_btn=True, token=token)
        )
        return

    # --- Data is valid
    command = (
        f"/{'buy' if transaction_type == 'BUY' else 'sell'} "
        f"{symbol} {quantity} {unit_price}"
    )

    # Keep the transaction pending; nothing is saved to the database here
    token = uuid4().hex[:8]
    context.user_data["pending_screenshot_transaction"] = {
        "token": token,
        "ocr_text": text,
        "transaction_type": transaction_type,
        "symbol": symbol,
        "quantity": quantity,
        "unit_price": unit_price,
        "total_cost": total_cost,
    }

    lines = [
        f"{translate(language, 'valid_identity_title')}",
        "",
        f"{translate(language, 'tx_type_label')} <b>{transaction_type}</b>",
        f"Symbol: <b>{escape(symbol)}</b>",
        f"{translate(language, 'quantity_label')} <b>{quantity}</b>",
        f"{translate(language, 'tx_unit_price_label')} <b>{unit_price}</b>",
        f"{translate(language, 'value_label')} <b>{total_cost:.6f}</b>",
        "",
        f"{translate(language, 'proposed_command_label')}",
        f"<pre>{escape(command)}  </pre>",
    ]

    if warnings:
        lines.extend([
            "",
            f"{translate(language, 'warnings_label')}"
        ])
        lines.extend(f"- {warning}" for warning in warnings)

    lines.extend([
        "",
        f"{translate(language, 'ocr_confirm_label')}",
    ])

    message_content = "\n".join(lines)

    await message.reply_text(
        message_content,
        parse_mode="HTML",
        reply_markup=screenshot_confirmation_keyboard(token, language, ai_btn=True),
    )
