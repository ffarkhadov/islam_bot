"""Main application entry point"""

import asyncio
import logging
import sys

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from bot.config import config
from bot.handlers import partner, payment, start
from bot.routers.payment_router import setup_webhook_routes
from bot.utils.database import dispose_engine

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stdout
)

logger = logging.getLogger(__name__)

# Global bot instance (for webhook access)
bot: Bot
# Global scheduler instance
scheduler: AsyncIOScheduler


async def main() -> None:
    """Initialize bot and start polling"""
    global bot, scheduler
    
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
    dp.include_router(partner.router)
    
    # Initialize and start scheduler
    scheduler = AsyncIOScheduler()
    
    # Register periodic tasks
    from apscheduler.triggers.interval import IntervalTrigger
    from bot.schedulers.expiration_checker import check_subscription_expirations
    
    scheduler.add_job(
        check_subscription_expirations,
        trigger=IntervalTrigger(minutes=5),
        args=[bot, scheduler],
        id="expiration_checker",
        replace_existing=True,
        max_instances=1  # Prevent overlap
    )
    
    scheduler.start()
    logger.info("Scheduler started with expiration checker (every 5 minutes)")
    
    logger.info("Bot started successfully")
    logger.info(f"Admin IDs: {config.admin_ids_list}")
    
    try:
        # Start polling
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        # Cleanup
        scheduler.shutdown(wait=True)
        await bot.session.close()
        await dispose_engine()
        logger.info("Bot stopped")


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

