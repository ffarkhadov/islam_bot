"""Admin router configuration with authorization middleware"""

from aiogram import Router

from bot.handlers import admin
from bot.middlewares.admin_check import AdminCheckMiddleware


def setup_admin_router() -> Router:
    """
    Configure admin router with authorization middleware.
    
    Returns:
        Configured Router for admin handlers
    """
    router = Router()
    
    # Add admin authorization middleware
    router.message.middleware(AdminCheckMiddleware())
    router.callback_query.middleware(AdminCheckMiddleware())
    
    # Include admin handlers
    router.include_router(admin.router)
    
    return router

