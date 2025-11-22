"""Main application entry point"""

import asyncio
import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError, TelegramRetryAfter
from aiogram.types import ErrorEvent
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from bot.config import config
from bot.handlers import partner, payment, start
from bot.routers.payment_router import setup_webhook_routes
from bot.routers.admin_router import setup_admin_router
from bot.routers.partner_router import setup_partner_router
from bot.routers.user_router import setup_user_router
from bot.utils.database import dispose_engine

# Create logs directory if it doesn't exist
logs_dir = Path("logs")
logs_dir.mkdir(exist_ok=True)

# Configure logging with rotation
logging.basicConfig(
    level=logging.INFO if config.bot_token else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        # Console handler
        logging.StreamHandler(sys.stdout),
        # File handler with rotation (10MB max, keep 5 backups)
        RotatingFileHandler(
            logs_dir / "bot.log",
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
            encoding="utf-8"
        )
    ]
)

logger = logging.getLogger(__name__)

# Global bot instance (for webhook access)
bot: Bot
# Global scheduler instance
scheduler: AsyncIOScheduler


async def error_handler(event: ErrorEvent) -> None:
    """
    Global error handler for all bot errors.
    
    Catches and logs exceptions, sends user-friendly messages.
    """
    logger.error(
        f"Update {event.update} caused error: {event.exception}",
        exc_info=True
    )
    
    # Try to notify user of error
    try:
        if event.update.message:
            await event.update.message.answer(
                "⚠️ Произошла ошибка при обработке запроса.\n\n"
                "Попробуйте позже или обратитесь в поддержку."
            )
        elif event.update.callback_query:
            await event.update.callback_query.answer(
                "Произошла ошибка. Попробуйте позже.",
                show_alert=True
            )
    except Exception as e:
        logger.error(f"Failed to send error message to user: {e}")


async def telegram_error_handler(event: ErrorEvent) -> None:
    """
    Handle specific Telegram API errors.
    """
    exception = event.exception
    
    if isinstance(exception, TelegramForbiddenError):
        # User blocked bot
        logger.warning(f"User blocked bot: {event.update}")
    elif isinstance(exception, TelegramBadRequest):
        # Invalid request
        logger.error(f"Bad request: {exception}")
    elif isinstance(exception, TelegramRetryAfter):
        # Rate limit hit
        logger.warning(f"Rate limit hit, retry after {exception.retry_after} seconds")
    else:
        # Other errors
        await error_handler(event)


async def main() -> None:
    """Initialize bot and start polling"""
    global bot, scheduler
    
    logger.info("Starting bot initialization...")
    
    # Initialize Bot instance
    bot = Bot(
        token=config.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    # Initialize Dispatcher
    dp = Dispatcher()
    
    # Register error handlers
    dp.error.register(telegram_error_handler)
    dp.error.register(error_handler)
    
    # Register routers in order of priority
    # 1. Payment webhooks (highest priority)
    dp.include_router(payment.router)
    
    # 2. Admin routes (protected by middleware)
    admin_router = setup_admin_router()
    dp.include_router(admin_router)
    
    # 3. Partner routes
    partner_router = setup_partner_router()
    dp.include_router(partner_router)
    
    # 4. User menu and public routes
    user_router = setup_user_router()
    dp.include_router(user_router)
    
    # 5. Start command (should be last to catch all /start variants)
    dp.include_router(start.router)
    
    logger.info("All routers registered")
    
    # Initialize and start scheduler
    scheduler = AsyncIOScheduler()
    
    # Register periodic tasks
    from apscheduler.triggers.interval import IntervalTrigger
    from bot.schedulers.expiration_checker import check_subscription_expirations
    from bot.schedulers.recurring_payment import check_recurring_payments
    
    # Expiration checker (every 5 minutes)
    scheduler.add_job(
        check_subscription_expirations,
        trigger=IntervalTrigger(minutes=5),
        args=[bot, scheduler],
        id="expiration_checker",
        replace_existing=True,
        max_instances=1  # Prevent overlap
    )
    
    # Recurring payment checker (every hour)
    scheduler.add_job(
        check_recurring_payments,
        trigger=IntervalTrigger(hours=1),
        args=[bot],
        id="recurring_payment_checker",
        replace_existing=True,
        max_instances=1
    )
    
    scheduler.start()
    logger.info("Scheduler started with periodic tasks")
    
    logger.info("Bot started successfully")
    logger.info(f"Admin IDs: {config.admin_ids_list}")
    logger.info(f"Private Channel ID: {config.private_channel_id}")
    
    try:
        # Start polling
        logger.info("Starting polling...")
        await dp.start_polling(
            bot,
            allowed_updates=dp.resolve_used_update_types(),
            drop_pending_updates=True  # Skip updates received while bot was offline
        )
    except Exception as e:
        logger.error(f"Fatal error during polling: {e}", exc_info=True)
        raise
    finally:
        # Cleanup
        logger.info("Shutting down...")
        scheduler.shutdown(wait=True)
        await bot.session.close()
        await dispose_engine()
        logger.info("Bot stopped cleanly")


async def start_webhook_server() -> None:
    """
    Start aiohttp webhook server (alternative to polling).
    
    Use this in production for better performance and reliability.
    """
    global bot
    
    # Initialize Bot instance
    bot = Bot(
        token=config.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    # Initialize Dispatcher
    dp = Dispatcher()
    
    # Register routers
    dp.include_router(start.router)
    dp.include_router(payment.router)
    
    # Setup webhook server
    app = web.Application()
    setup_webhook_routes(app)
    
    # Setup bot webhook
    # await bot.set_webhook(
    #     url=f"{config.webhook_base_url}/webhooks/telegram",
    #     allowed_updates=dp.resolve_used_update_types()
    # )
    
    logger.info("Webhook server started on port 8080")
    
    # Run server
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", 8080)
    await site.start()
    
    # Keep running
    await asyncio.Event().wait()


if __name__ == "__main__":
    """
    Run bot in polling mode.
    
    For webhook mode, use start_webhook_server() instead.
    """
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")

