"""Recurring payment scheduler"""

from datetime import datetime, timedelta

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.date import DateTrigger

from bot.config import config
from bot.models import User
from bot.services.notification_service import send_renewal_success
from bot.utils.database import get_session


async def trigger_recurring_payment(
    bot: Bot, user_id: int, subscription_id: int
) -> None:
    """
    Trigger recurring payment 3 days before subscription expiration.
    
    This function would call lava.top API to charge the saved payment profile.
    
    Args:
        bot: Aiogram Bot instance
        user_id: User's Telegram ID
        subscription_id: Subscription ID to renew
        
    Note: This is a stub. Actual implementation requires lava.top recurring charge API.
    """
    # TODO: Implement actual lava.top recurring charge API call
    # Example:
    # async with aiohttp.ClientSession() as session:
    #     payload = {
    #         "payment_profile_id": user.payment_profile_id,
    #         "amount": tariff.price_rub,
    #         "order_id": generate_unique_order_id(),
    #         "webhook_url": f"{config.base_url}/webhooks/lava/payment",
    #         "metadata": {
    #             "user_id": user_id,
    #             "subscription_id": subscription_id,
    #             "event_type": "recurring_renewal"
    #         }
    #     }
    #     headers = {
    #         "Authorization": f"Bearer {config.lava_api_key}",
    #         "Content-Type": "application/json"
    #     }
    #     async with session.post(
    #         "https://api.lava.top/v1/payments/charge",
    #         json=payload,
    #         headers=headers
    #     ) as resp:
    #         data = await resp.json()
    #         # Payment success/failure handled by webhook
    
    print(f"Recurring payment triggered for user {user_id}, subscription {subscription_id}")


def schedule_recurring_payment(
    scheduler: AsyncIOScheduler,
    bot: Bot,
    user: User,
    subscription_id: int,
    subscription_end_date: datetime
) -> str:
    """
    Schedule recurring payment 3 days before subscription expires.
    
    Args:
        scheduler: APScheduler instance
        bot: Aiogram Bot instance
        user: User instance
        subscription_id: Subscription ID
        subscription_end_date: Subscription expiration date
        
    Returns:
        Job ID for cancellation if needed
    """
    # Schedule 3 days before expiration
    trigger_time = subscription_end_date - timedelta(days=3)
    
    # Only schedule if trigger time is in the future
    if trigger_time <= datetime.now():
        return ""
    
    job_id = f"recurring_payment_{user.id}_{subscription_id}"
    
    scheduler.add_job(
        trigger_recurring_payment,
        trigger=DateTrigger(run_date=trigger_time),
        args=[bot, user.telegram_id, subscription_id],
        id=job_id,
        replace_existing=True,
        misfire_grace_time=3600  # Allow 1 hour grace for missed executions
    )
    
    return job_id


def cancel_recurring_payment_job(scheduler: AsyncIOScheduler, job_id: str) -> None:
    """
    Cancel scheduled recurring payment job.
    
    Args:
        scheduler: APScheduler instance
        job_id: Job ID to cancel
    """
    try:
        scheduler.remove_job(job_id)
    except Exception as e:
        print(f"Error cancelling job {job_id}: {e}")

