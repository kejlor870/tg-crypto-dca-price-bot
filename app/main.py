import logging
import sqlite3

from telegram import BotCommand
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, MessageHandler, filters, ContextTypes

from app.config import load_config
from app.handlers import button_handler, start, buy_command, sell_command, handle_inline_command, portfolio_command, \
    history_command, settings_command, admin_command, handle_screenshot
from database.database import Database
from database.transaction_repository import TransactionRepository
from services.activity_chart_service import ActivityChartService
from services.backup_service import BackupService
from services.gemini_rate_limiter import GeminiRateLimiter
from services.gemini_transaction_extractor import GeminiTransactionExtractor
from services.logging_service import LoggingService
from services.ocr_service import OCRService
from services.transaction_parser import TransactionParser
from services.transaction_service import TransactionService

logger = logging.getLogger(__name__)


def main() -> None:
    LoggingService().configure()
    logger.info("Starting Telegram bot")

    config = load_config()

    # Implementing Gemini AI
    gemini_extractor = None

    if config.gemini_api_key:
        gemini_extractor = GeminiTransactionExtractor(
            api_key=config.gemini_api_key,
            model=config.gemini_model,
        )

    gemini_rate_limiter = GeminiRateLimiter(
        max_requests=1000,    # 10 requests
        window_seconds=60,  # on 60 seconds
    )

    # Create folder for database if it not exists
    config.database_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    db = Database(str(config.database_path))

    try:
        # Create db table if not exists
        db.initialize()
        logger.info("Database initialized successfully")

        # Connect db to repository and service
        repository = TransactionRepository(db.connection)
        service = TransactionService(repository)

        # Rebuild portfolio separately for each user in the database.
        user_ids = set(repository.get_user_ids())
        user_ids.add(config.telegram_user_id)

        for user_id in user_ids:
            service.rebuild_portfolios(user_id)

        # Create telegram app
        application = (
            Application.builder()
            .token(config.telegram_bot_token)
            .post_init(post_init)
            .build()
        )

        # Error handler reported by python-telegram-bot
        application.add_error_handler(error_handler)

        # Data for handlers
        application.bot_data["telegram_user_id"] = config.telegram_user_id
        application.bot_data["transaction_service"] = service
        application.bot_data["database"] = db
        application.bot_data["activity_chart_service"] = (ActivityChartService())
        application.bot_data["backup_service"] = BackupService(config.database_path)
        application.bot_data["ocr_service"] = OCRService()
        application.bot_data["transaction_parser"] = TransactionParser()
        application.bot_data["gemini_extractor"] = gemini_extractor
        application.bot_data["gemini_rate_limiter"] = gemini_rate_limiter

        application.add_handler(CommandHandler("start", start))
        application.add_handler(CommandHandler("buy", buy_command))
        application.add_handler(CommandHandler("sell", sell_command))
        application.add_handler(CommandHandler("portfolio", portfolio_command))
        application.add_handler(CommandHandler("history", history_command))
        application.add_handler(CommandHandler("settings", settings_command))
        application.add_handler(CommandHandler("admin", admin_command))
        application.add_handler(MessageHandler(filters.PHOTO, handle_screenshot))
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_inline_command))
        application.add_handler(CallbackQueryHandler(button_handler))

        print("Bot is starting...")
        print("Application initialized successfully.")
        logger.info(
            "Loaded my portfolios: %d",
            len(service.get_all_portfolios(config.telegram_user_id)),
        )
        logger.info("Loaded users: %d", len(service._portfolios))
        logger.info(
            "Loaded all saved portfolios: %d",
            sum(len(p) for p in service._portfolios.values()),
        )
        application.run_polling()

    finally:
        # Close db after bot stop
        try:
            db.close()
            logger.info("Database connection closed")

        except sqlite3.Error:
            logger.exception("Failed to close database connection")

        logger.info("Bot process is shutting down")


# Add command list to bot
async def post_init(application: Application) -> None:
    commands = [
        BotCommand("start", "Show main menu"),
        BotCommand("buy", "Record a crypto purchase"),
        BotCommand("sell", "Record a crypto sale"),
        BotCommand("portfolio", "Show current portfolio"),
        BotCommand("history", "Show transaction history"),
        BotCommand("settings", "Change settings like language, do backup, reset"),
    ]

    await application.bot.set_my_commands(commands)


# Logger for python-telegram-bot
async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    if context.error is not None:
        logger.error(
            "Unhandled exception while processing Telegram update",
            exc_info=context.error,
        )


if __name__ == "__main__":
    print("Started!")
    main()
