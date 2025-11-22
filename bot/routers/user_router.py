"""User router for menu navigation and public commands"""

from aiogram import Router

from bot.handlers import menu


def setup_user_router() -> Router:
    """
    Configure user router for menu and general user commands.
    
    Returns:
        Configured Router for user handlers
    """
    router = Router()
    
    # Include menu handlers
    router.include_router(menu.router)
    
    return router

