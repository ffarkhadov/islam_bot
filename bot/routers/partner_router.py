"""Partner router configuration"""

from aiogram import Router

from bot.handlers import partner

# Create partner router
router = Router()
router.include_router(partner.router)

