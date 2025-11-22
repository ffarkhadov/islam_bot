"""Expiration reminder scheduler"""

from datetime import datetime, timedelta

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.date import DateTrigger
from sqlalchemy import select

from bot.config import config
from bot.models import User
from bot.models.enums import SubscriptionStatus
from bot.services.notification_service import (
    send_expiration_reminder_1hour,
    send_expiration_reminder_24hours,
)
from bot.utils.database import get_session


async def send_scheduled_reminder(
    bot: Bot, user_id: int, reminder_type: str
) -> None:
    """
    Send scheduled reminder notification.
    
    Checks user status before sending to avoid sending to renewed users.
    
    Args:
        bot: Aiogram Bot instance
        user_id: User's Telegram ID
        reminder_type: "1hour" or "24hours"
    """
    async with get_session() as session:
        result = await session.execute(
            select(User).where(User.telegram_id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            print(f"User {user_id} not found for reminder")
            return
        
        # Only send reminder if user is still expired
        if user.status != SubscriptionStatus.EXPIRED:
            print(f"User {user_id} is {user.status}, skipping reminder")
            return
        
        if not user.subscription_end_at:
            print(f"User {user_id} has no expiration date")
            return
        
        try:
            if reminder_type == "1hour":
                await send_expiration_reminder_1hour(bot, user, user.subscription_end_at)
            elif reminder_type == "24hours":
                video_file_id = config.expiration_reminder_video_file_id or None
                await send_expiration_reminder_24hours(
                    bot, user, user.subscription_end_at, video_file_id
                )
            
            print(f"Sent {reminder_type} reminder to user {user_id}")
            
        except Exception as e:
            print(f"Error sending {reminder_type} reminder to user {user_id}: {e}")


def schedule_expiration_reminders(
    scheduler: AsyncIOScheduler,
    bot: Bot,
    user: User,
    expiration_date: datetime
) -> tuple[str, str]:
    """
    Schedule expiration reminder notifications.
    
    Schedules two reminders:
    - 1 hour after expiration
    - 24 hours after expiration (with video)
    
    Args:
        scheduler: APScheduler instance
        bot: Aiogram Bot instance
        user: User instance
        expiration_date: Subscription expiration date
        
    Returns:
        Tuple of (1hour_job_id, 24hours_job_id)
    """
    # Schedule 1-hour reminder
    reminder_1hour_time = expiration_date + timedelta(hours=1)
    job_id_1hour = f"reminder_1hour_{user.id}_{int(expiration_date.timestamp())}"
    
    if reminder_1hour_time > datetime.now():
        scheduler.add_job(
            send_scheduled_reminder,
            trigger=DateTrigger(run_date=reminder_1hour_time),
            args=[bot, user.telegram_id, "1hour"],
            id=job_id_1hour,
            replace_existing=True,
            misfire_grace_time=600  # 10 minutes grace
        )
    
    # Schedule 24-hour reminder
    reminder_24hours_time = expiration_date + timedelta(hours=24)
    job_id_24hours = f"reminder_24hours_{user.id}_{int(expiration_date.timestamp())}"
    
    if reminder_24hours_time > datetime.now():
        scheduler.add_job(
            send_scheduled_reminder,
            trigger=DateTrigger(run_date=reminder_24hours_time),
            args=[bot, user.telegram_id, "24hours"],
            id=job_id_24hours,
            replace_existing=True,
            misfire_grace_time=600  # 10 minutes grace
        )
    
    return (job_id_1hour, job_id_24hours)


def cancel_expiration_reminders(
    scheduler: AsyncIOScheduler, user_id: int, expiration_timestamp: int
) -> None:
    """
    Cancel scheduled expiration reminders when user renews.
    
    Args:
        scheduler: APScheduler instance
        user_id: User's ID (not Telegram ID)
        expiration_timestamp: Unix timestamp of expiration date
    """
    job_id_1hour = f"reminder_1hour_{user_id}_{expiration_timestamp}"
    job_id_24hours = f"reminder_24hours_{user_id}_{expiration_timestamp}"
    
    try:
        scheduler.remove_job(job_id_1hour)
        print(f"Cancelled 1-hour reminder for user {user_id}")
    except Exception:
        pass  # Job may not exist or already executed
    
    try:
        scheduler.remove_job(job_id_24hours)
        print(f"Cancelled 24-hour reminder for user {user_id}")
    except Exception:
        pass  # Job may not exist or already executed

