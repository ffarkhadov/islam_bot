"""Notification service for sending messages to users"""

from datetime import datetime

from aiogram import Bot
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.models import User


async def send_renewal_success(
    bot: Bot, user: User, new_end_date: datetime
) -> None:
    """
    Send subscription renewal success notification.
    
    Args:
        bot: Aiogram Bot instance
        user: User instance
        new_end_date: New subscription expiration date
    """
    text = (
        "✅ Подписка успешно продлена!\n\n"
        f"Ваша подписка активна до: {new_end_date.strftime('%d.%m.%Y %H:%M')}\n\n"
        "Спасибо за то, что остаетесь с нами! 🎉"
    )
    
    try:
        await bot.send_message(user.telegram_id, text)
    except Exception as e:
        print(f"Error sending renewal success to user {user.telegram_id}: {e}")


async def send_payment_failure(
    bot: Bot, user: User, failure_reason: str
) -> None:
    """
    Send payment failure notification with grace period warning.
    
    Args:
        bot: Aiogram Bot instance
        user: User instance
        failure_reason: Reason for payment failure
    """
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="💳 Обновить способ оплаты",
                callback_data="update_payment_method"
            )
        ],
        [
            InlineKeyboardButton(
                text="📞 Связаться с поддержкой",
                url="https://t.me/support_username"
            )
        ]
    ])
    
    grace_period_end = user.grace_period_end
    if grace_period_end:
        grace_period_text = grace_period_end.strftime('%d.%m.%Y %H:%M')
    else:
        grace_period_text = "3 дня"
    
    text = (
        "⚠️ Не удалось продлить подписку\n\n"
        f"Причина: {failure_reason}\n\n"
        f"У вас есть до {grace_period_text} для обновления способа оплаты. "
        "После этого доступ к каналу будет закрыт.\n\n"
        "Обновите данные карты или свяжитесь с поддержкой."
    )
    
    try:
        await bot.send_message(
            user.telegram_id,
            text,
            reply_markup=keyboard
        )
    except Exception as e:
        print(f"Error sending payment failure to user {user.telegram_id}: {e}")


async def send_expiration_reminder_1hour(
    bot: Bot, user: User, expiration_date: datetime
) -> None:
    """
    Send 1-hour expiration reminder.
    
    Args:
        bot: Aiogram Bot instance
        user: User instance
        expiration_date: Subscription expiration date
    """
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🔄 Продлить подписку",
                callback_data="renew_subscription"
            )
        ]
    ])
    
    text = (
        "⏰ Напоминание о подписке\n\n"
        f"Ваша подписка истекла {expiration_date.strftime('%d.%m.%Y %H:%M')}\n\n"
        "Продлите подписку, чтобы сохранить доступ к эксклюзивным материалам!"
    )
    
    try:
        await bot.send_message(
            user.telegram_id,
            text,
            reply_markup=keyboard
        )
    except Exception as e:
        print(f"Error sending 1-hour reminder to user {user.telegram_id}: {e}")


async def send_expiration_reminder_24hours(
    bot: Bot, user: User, expiration_date: datetime, video_file_id: str | None = None
) -> None:
    """
    Send 24-hour expiration reminder with video.
    
    Args:
        bot: Aiogram Bot instance
        user: User instance
        expiration_date: Subscription expiration date
        video_file_id: Optional video file ID
    """
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🔄 Продлить подписку",
                callback_data="renew_subscription"
            )
        ]
    ])
    
    text = (
        "📢 Последнее напоминание!\n\n"
        f"Ваша подписка истекла {expiration_date.strftime('%d.%m.%Y %H:%M')}\n\n"
        "Не упустите возможность вернуться в наше сообщество! "
        "Продлите подписку прямо сейчас. 🎯"
    )
    
    try:
        if video_file_id:
            await bot.send_video(
                user.telegram_id,
                video=video_file_id,
                caption=text,
                reply_markup=keyboard
            )
        else:
            await bot.send_message(
                user.telegram_id,
                text,
                reply_markup=keyboard
            )
    except Exception as e:
        print(f"Error sending 24-hour reminder to user {user.telegram_id}: {e}")

