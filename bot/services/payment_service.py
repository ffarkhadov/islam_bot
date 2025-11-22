"""Payment processing service with lava.top integration"""

from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import config
from bot.models import Payment, Subscription, Tariff, User
from bot.models.enums import PaymentMethod, PaymentStatus
from bot.services.subscription_service import create_subscription


async def create_payment_order_lava(
    user_id: int,
    tariff: Tariff,
    payment_method: PaymentMethod,
    referral_code: str | None = None
) -> dict[str, Any]:
    """
    Create payment order via lava.top API.
    
    Args:
        user_id: User's Telegram ID
        tariff: Selected tariff
        payment_method: Payment method (card/crypto)
        referral_code: Optional partner referral code
        
    Returns:
        dict with 'payment_url' and 'order_id'
        
    Note: This is a stub implementation. Actual lava.top API integration
    requires HTTP client (aiohttp) and proper API documentation.
    """
    # TODO: Implement actual lava.top API call
    # Example structure:
    # async with aiohttp.ClientSession() as session:
    #     payload = {
    #         "amount": tariff.price_rub,
    #         "order_id": generate_unique_order_id(),
    #         "payment_method": payment_method,
    #         "webhook_url": f"{config.base_url}/webhooks/lava/payment",
    #         "success_url": "https://t.me/your_bot",
    #         "metadata": {
    #             "user_id": user_id,
    #             "tariff_id": tariff.id,
    #             "referral_code": referral_code
    #         }
    #     }
    #     headers = {
    #         "Authorization": f"Bearer {config.lava_api_key}",
    #         "Content-Type": "application/json"
    #     }
    #     async with session.post(
    #         "https://api.lava.top/v1/payments/create",
    #         json=payload,
    #         headers=headers
    #     ) as resp:
    #         data = await resp.json()
    #         return {
    #             "payment_url": data["payment_url"],
    #             "order_id": data["order_id"]
    #         }
    
    # Stub return for development
    import uuid
    order_id = str(uuid.uuid4())
    return {
        "payment_url": f"https://lava.top/pay/{order_id}",
        "order_id": order_id
    }


async def process_successful_payment(
    session: AsyncSession, webhook_data: dict[str, Any]
) -> bool:
    """
    Process successful payment webhook with idempotency protection.
    
    Args:
        session: Database session
        webhook_data: Webhook payload from lava.top
        
    Returns:
        True if processed successfully, False if duplicate
        
    Expected webhook_data structure:
    {
        "event": "payment.success",
        "order_id": "unique-idempotency-key",
        "amount": 1500,
        "payment_method": "card",
        "payment_profile_id": "prof_xxx",  # for recurring
        "metadata": {
            "user_id": 123456789,
            "tariff_id": 1,
            "referral_code": "PARTNER123"
        }
    }
    """
    order_id = webhook_data.get("order_id")
    
    if not order_id:
        raise ValueError("Missing order_id in webhook data")
    
    # Check idempotency - ensure payment not already processed
    result = await session.execute(
        select(Payment).where(Payment.idempotency_key == order_id)
    )
    existing_payment = result.scalar_one_or_none()
    
    if existing_payment:
        # Duplicate webhook, already processed
        return False
    
    # Extract metadata
    metadata = webhook_data.get("metadata", {})
    user_id = metadata.get("user_id")
    tariff_id = metadata.get("tariff_id")
    referral_code = metadata.get("referral_code")
    
    if not user_id or not tariff_id:
        raise ValueError("Missing user_id or tariff_id in metadata")
    
    # Get user and tariff
    user_result = await session.execute(
        select(User).where(User.telegram_id == user_id)
    )
    user = user_result.scalar_one_or_none()
    
    if not user:
        raise ValueError(f"User not found: {user_id}")
    
    tariff_result = await session.execute(
        select(Tariff).where(Tariff.id == tariff_id)
    )
    tariff = tariff_result.scalar_one_or_none()
    
    if not tariff:
        raise ValueError(f"Tariff not found: {tariff_id}")
    
    # Determine if recurring
    payment_method = webhook_data.get("payment_method", "card")
    payment_profile_id = webhook_data.get("payment_profile_id")
    is_recurring = payment_method == "card" and payment_profile_id is not None
    
    # Create subscription
    subscription = await create_subscription(
        session, user, tariff, payment_method, is_recurring
    )
    
    # Update user payment profile if recurring
    if is_recurring:
        user.payment_profile_id = payment_profile_id
    
    # Calculate and credit partner commission if referral
    partner_commission_rub = None
    if referral_code:
        from bot.services.partner_service import (
            credit_partner_commission,
            get_partner_by_referral_code,
        )
        
        partner = await get_partner_by_referral_code(session, referral_code)
        if partner:
            try:
                await credit_partner_commission(
                    session, payment, partner, config.partner_commission_rate
                )
                partner_commission_rub = int(tariff.price_rub * config.partner_commission_rate)
                print(f"Credited {partner_commission_rub} rub to partner {partner.id}")
            except ValueError as e:
                print(f"Error crediting commission: {e}")
        else:
            print(f"Partner not found for referral code: {referral_code}")
    
    # Create payment record (with idempotency key)
    payment = Payment(
        idempotency_key=order_id,
        user_id=user.id,
        subscription_id=subscription.id,
        amount_rub=tariff.price_rub,
        payment_method=payment_method,
        payment_profile_id=payment_profile_id,
        status=PaymentStatus.SUCCESS,
        referral_code=referral_code,
        partner_commission_rub=partner_commission_rub,
        completed_at=datetime.now()
    )
    
    session.add(payment)
    await session.commit()
    
    return True


async def handle_payment_failure(
    session: AsyncSession, webhook_data: dict[str, Any]
) -> None:
    """
    Handle failed recurring payment with grace period logic.
    
    Args:
        session: Database session
        webhook_data: Webhook payload from lava.top
        
    Expected webhook_data structure:
    {
        "event": "payment.failed",
        "order_id": "unique-id",
        "failure_reason": "insufficient_funds",
        "metadata": {
            "user_id": 123456789
        }
    }
    """
    from datetime import timedelta
    from bot.models.enums import SubscriptionStatus
    
    order_id = webhook_data.get("order_id")
    failure_reason = webhook_data.get("failure_reason", "Unknown")
    metadata = webhook_data.get("metadata", {})
    user_id = metadata.get("user_id")
    
    if not user_id:
        raise ValueError("Missing user_id in metadata")
    
    # Get user
    result = await session.execute(
        select(User).where(User.telegram_id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise ValueError(f"User not found: {user_id}")
    
    # Create failed payment record
    payment = Payment(
        idempotency_key=order_id,
        user_id=user.id,
        subscription_id=None,
        amount_rub=0,
        payment_method=PaymentMethod.CARD,
        status=PaymentStatus.FAILED,
        completed_at=datetime.now()
    )
    
    # Set user to grace period
    user.status = SubscriptionStatus.GRACE_PERIOD
    user.grace_period_end = datetime.now() + timedelta(days=3)
    
    session.add(payment)
    await session.commit()

