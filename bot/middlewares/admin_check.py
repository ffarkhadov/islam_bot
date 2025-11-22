"""Admin authorization middleware"""

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery

from bot.config import config


class AdminCheckMiddleware(BaseMiddleware):
    """
    Middleware to restrict access to admin-only commands.
    
    Checks if user's Telegram ID is in the ADMIN_IDS list.
    """
    
    async def __call__(
        self,
        handler: Callable[[Message | CallbackQuery, dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: dict[str, Any]
    ) -> Any:
        """
        Check if user is admin before proceeding.
        
        Args:
            handler: Next handler in chain
            event: Telegram event (Message or CallbackQuery)
            data: Handler data
            
        Returns:
            Handler result or None if unauthorized
        """
        user = event.from_user
        
        if not user:
            return None
        
        # Check if user is admin
        if user.id not in config.admin_ids_list:
            if isinstance(event, Message):
                await event.answer("⛔ У вас нет прав доступа к этой команде.")
            elif isinstance(event, CallbackQuery):
                await event.answer("⛔ У вас нет прав доступа.", show_alert=True)
            return None
        
        # User is admin, proceed
        return await handler(event, data)

