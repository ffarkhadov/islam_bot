"""Telegram channel access management service"""

from datetime import datetime

from aiogram import Bot
from aiogram.types import ChatInviteLink


async def grant_channel_access(bot: Bot, user_id: int, channel_id: str) -> str:
    """
    Generate single-use invite link for user to join channel.
    
    Args:
        bot: Aiogram Bot instance
        user_id: Telegram user ID
        channel_id: Channel ID (e.g., "@channelname" or "-1001234567890")
        
    Returns:
        Invite link URL
        
    Note: Bot must be admin in channel with can_invite_users permission.
    """
    # Create single-use invite link
    invite_link: ChatInviteLink = await bot.create_chat_invite_link(
        chat_id=channel_id,
        member_limit=1,  # Single use only
        name=f"Sub_{user_id}_{int(datetime.now().timestamp())}"
    )
    
    return invite_link.invite_link


async def revoke_channel_access(bot: Bot, user_id: int, channel_id: str) -> None:
    """
    Remove user from channel without permanent ban.
    
    Uses ban + immediate unban pattern to remove user while allowing
    them to rejoin later if they renew subscription.
    
    Args:
        bot: Aiogram Bot instance
        user_id: Telegram user ID
        channel_id: Channel ID
        
    Note: Bot must be admin in channel with can_restrict_members permission.
    """
    try:
        # Ban user (removes from channel)
        await bot.ban_chat_member(chat_id=channel_id, user_id=user_id)
        
        # Immediately unban to allow future joins
        await bot.unban_chat_member(chat_id=channel_id, user_id=user_id)
    except Exception as e:
        # Log error but don't raise - user might have already left
        print(f"Error revoking access for user {user_id}: {e}")

