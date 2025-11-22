"""Payment webhook router for lava.top integration"""

import hashlib
import hmac
from typing import Any

from aiohttp import web

from bot.config import config
from bot.services.channel_service import grant_channel_access
from bot.services.payment_service import process_successful_payment
from bot.utils.database import get_session


def verify_webhook_signature(payload: bytes, signature: str) -> bool:
    """
    Verify HMAC signature from lava.top webhook.
    
    Args:
        payload: Raw request body
        signature: Signature from X-Signature header
        
    Returns:
        True if signature is valid
    """
    expected_signature = hmac.new(
        config.lava_webhook_secret.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(expected_signature, signature)


async def payment_webhook_handler(request: web.Request) -> web.Response:
    """
    Handle payment webhook from lava.top.
    
    POST /webhooks/lava/payment
    
    Expected payload:
    {
        "event": "payment.success" | "payment.failed",
        "order_id": "unique-idempotency-key",
        "amount": 1500,
        "payment_method": "card" | "crypto",
        "payment_profile_id": "prof_xxx",  # for recurring
        "metadata": {
            "user_id": 123456789,
            "tariff_id": 1,
            "referral_code": "PARTNER123"
        }
    }
    """
    # Verify signature
    signature = request.headers.get("X-Signature", "")
    payload = await request.read()
    
    if not verify_webhook_signature(payload, signature):
        return web.json_response(
            {"error": "Invalid signature"},
            status=401
        )
    
    # Parse JSON body
    try:
        webhook_data: dict[str, Any] = await request.json()
    except Exception as e:
        return web.json_response(
            {"error": f"Invalid JSON: {e}"},
            status=400
        )
    
    event = webhook_data.get("event")
    
    if event == "payment.success":
        try:
            async with get_session() as session:
                # Process payment and create subscription
                processed = await process_successful_payment(session, webhook_data)
                
                if not processed:
                    # Duplicate webhook, already handled
                    return web.json_response({"status": "duplicate"})
                
                # Get user for notifications
                from sqlalchemy import select
                from bot.models import User
                
                user_id = webhook_data.get("metadata", {}).get("user_id")
                if not user_id:
                    return web.json_response({"error": "Missing user_id"}, status=400)
                
                result = await session.execute(
                    select(User).where(User.telegram_id == user_id)
                )
                user = result.scalar_one_or_none()
                
                if not user:
                    return web.json_response({"error": "User not found"}, status=404)
                
                # Grant channel access
                from bot.main import bot  # Import bot instance
                
                try:
                    # Check if this is a renewal (user already has subscription history)
                    is_renewal = len(user.subscriptions) > 1
                    
                    if is_renewal and user.subscription_end_at:
                        # Send renewal success notification
                        from bot.services.notification_service import send_renewal_success
                        await send_renewal_success(bot, user, user.subscription_end_at)
                    else:
                        # First-time subscription - grant channel access
                        invite_link = await grant_channel_access(
                            bot, user_id, config.private_channel_id
                        )
                        
                        # Send notification with invite link
                        from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
                        
                        keyboard = InlineKeyboardMarkup(inline_keyboard=[
                            [
                                InlineKeyboardButton(
                                    text="🔓 Войти в канал",
                                    url=invite_link
                                )
                            ]
                        ])
                        
                        await bot.send_message(
                            user_id,
                            "✅ Оплата успешно получена!\n\n"
                            "Ваша подписка активирована. Нажмите кнопку ниже для входа в канал:",
                            reply_markup=keyboard
                        )
                except Exception as e:
                    print(f"Error in post-payment notification: {e}")
                
                return web.json_response({"status": "success"})
                
        except Exception as e:
            print(f"Error processing webhook: {e}")
            return web.json_response(
                {"error": str(e)},
                status=500
            )
    
    elif event == "payment.failed":
        # Handle payment failure
        try:
            async with get_session() as session:
                from bot.services.payment_service import handle_payment_failure
                from bot.services.notification_service import send_payment_failure
                from sqlalchemy import select
                from bot.models import User
                
                # Process payment failure
                await handle_payment_failure(session, webhook_data)
                
                # Get user for notification
                user_id = webhook_data.get("metadata", {}).get("user_id")
                if not user_id:
                    return web.json_response({"error": "Missing user_id"}, status=400)
                
                result = await session.execute(
                    select(User).where(User.telegram_id == user_id)
                )
                user = result.scalar_one_or_none()
                
                if not user:
                    return web.json_response({"error": "User not found"}, status=404)
                
                # Send failure notification
                from bot.main import bot
                failure_reason = webhook_data.get("failure_reason", "Unknown")
                await send_payment_failure(bot, user, failure_reason)
                
                return web.json_response({"status": "acknowledged"})
                
        except Exception as e:
            print(f"Error handling payment failure: {e}")
            return web.json_response(
                {"error": str(e)},
                status=500
            )
    
    else:
        return web.json_response(
            {"error": f"Unknown event: {event}"},
            status=400
        )


# Setup webhook routes
def setup_webhook_routes(app: web.Application) -> None:
    """Configure webhook routes for aiohttp application"""
    app.router.add_post("/webhooks/lava/payment", payment_webhook_handler)

