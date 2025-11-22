"""Subscription expiration checker - runs every 5 minutes"""

from datetime import datetime, timedelta

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select

from bot.config import config
from bot.models import User
from bot.models.enums import SubscriptionStatus
from bot.schedulers.reminder_sender import schedule_expiration_reminders
from bot.services.channel_service import revoke_channel_access
from bot.utils.database import get_session


async def check_subscription_expirations(bot: Bot, scheduler: AsyncIOScheduler) -> None:
    """
    Periodic task to check for expired subscriptions.
    
    Runs every 5 minutes to:
    1. Find users with expired active subscriptions
    2. Find users with expired grace periods
    3. Revoke channel access for expired users
    4. Schedule reminder notifications
    
    Args:
        bot: Aiogram Bot instance
        scheduler: APScheduler instance for scheduling reminders
    """
    now = datetime.now()
    
    async with get_session() as session:
        # Check active subscriptions that expired
        result = await session.execute(
            select(User)
            .where(User.status == SubscriptionStatus.ACTIVE)
            .where(User.subscription_end_at < now)
        )
        expired_active_users = result.scalars().all()
        
        for user in expired_active_users:
            try:
                # Update status to expired
                user.status = SubscriptionStatus.EXPIRED
                
                # Revoke channel access
                await revoke_channel_access(bot, user.telegram_id, config.private_channel_id)
                
                # Schedule expiration reminders
                if user.subscription_end_at:
                    schedule_expiration_reminders(
                        scheduler, bot, user, user.subscription_end_at
                    )
                
                print(f"User {user.telegram_id} subscription expired, access revoked")
                
            except Exception as e:
                print(f"Error processing expired user {user.telegram_id}: {e}")
        
        # Commit status changes for expired active users
        if expired_active_users:
            await session.commit()
        
        # Check grace period subscriptions that expired
        result = await session.execute(
            select(User)
            .where(User.status == SubscriptionStatus.GRACE_PERIOD)
            .where(User.grace_period_end < now)
        )
        expired_grace_users = result.scalars().all()
        
        for user in expired_grace_users:
            try:
                # Update status to expired
                user.status = SubscriptionStatus.EXPIRED
                
                # Revoke channel access (if not already revoked)
                await revoke_channel_access(bot, user.telegram_id, config.private_channel_id)
                
                # Schedule expiration reminders
                if user.subscription_end_at:
                    schedule_expiration_reminders(
                        scheduler, bot, user, user.subscription_end_at
                    )
                
                print(f"User {user.telegram_id} grace period expired, access revoked")
                
            except Exception as e:
                print(f"Error processing grace period user {user.telegram_id}: {e}")
        
        # Commit status changes for expired grace period users
        if expired_grace_users:
            await session.commit()
    
    total_processed = len(expired_active_users) + len(expired_grace_users)
    if total_processed > 0:
        print(f"Expiration check complete: {total_processed} users processed")

