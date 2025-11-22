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
                
                # Grant channel access
                from bot.main import bot  # Import bot instance
                
                user_id = webhook_data.get("metadata", {}).get("user_id")
                if user_id:
                    try:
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
                        print(f"Error granting channel access: {e}")
                
                return web.json_response({"status": "success"})
                
        except Exception as e:
            print(f"Error processing webhook: {e}")
            return web.json_response(
                {"error": str(e)},
                status=500
            )
    
    elif event == "payment.failed":
        # Handle payment failure (Phase 4)
        return web.json_response({"status": "acknowledged"})
    
    else:
        return web.json_response(
            {"error": f"Unknown event: {event}"},
            status=400
        )


# Setup webhook routes
def setup_webhook_routes(app: web.Application) -> None:
    """Configure webhook routes for aiohttp application"""
    app.router.add_post("/webhooks/lava/payment", payment_webhook_handler)

