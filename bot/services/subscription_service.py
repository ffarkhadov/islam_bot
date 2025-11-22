"""Subscription management service"""

from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.models import Subscription, Tariff, User
from bot.models.enums import SubscriptionStatus


async def get_user_by_telegram_id(
    session: AsyncSession, telegram_id: int
) -> User | None:
    """
    Get user by Telegram ID.
    
    Args:
        session: Database session
        telegram_id: Telegram user ID
        
    Returns:
        User instance or None if not found
    """
    result = await session.execute(
        select(User).where(User.telegram_id == telegram_id)
    )
    return result.scalar_one_or_none()


async def create_or_get_user(
    session: AsyncSession, telegram_id: int, username: str | None = None
) -> User:
    """
    Create a new user or return existing one.
    
    Args:
        session: Database session
        telegram_id: Telegram user ID
        username: Telegram username (optional)
        
    Returns:
        User instance (existing or newly created)
    """
    user = await get_user_by_telegram_id(session, telegram_id)
    
    if user:
        # Update username if changed
        if username and user.username != username:
            user.username = username
            await session.commit()
        return user
    
    # Create new user
    user = User(
        telegram_id=telegram_id,
        username=username,
        status=SubscriptionStatus.GUEST
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    
    return user


async def get_all_active_tariffs(session: AsyncSession) -> list[Tariff]:
    """
    Get all active tariffs for purchase.
    
    Args:
        session: Database session
        
    Returns:
        List of active Tariff instances
    """
    result = await session.execute(
        select(Tariff).where(Tariff.is_active == True).order_by(Tariff.duration_months)
    )
    return list(result.scalars().all())


async def get_tariff_by_id(session: AsyncSession, tariff_id: int) -> Tariff | None:
    """
    Get tariff by ID.
    
    Args:
        session: Database session
        tariff_id: Tariff ID
        
    Returns:
        Tariff instance or None if not found
    """
    result = await session.execute(
        select(Tariff).where(Tariff.id == tariff_id)
    )
    return result.scalar_one_or_none()


async def extend_subscription(
    session: AsyncSession, user: User, subscription: Subscription, months: int
) -> Subscription:
    """
    Extend subscription by specified number of months.
    
    Args:
        session: Database session
        user: User instance
        subscription: Current subscription
        months: Number of months to extend
        
    Returns:
        Updated Subscription instance
    """
    # Extend end date
    subscription.end_date = subscription.end_date + timedelta(days=30 * months)
    
    # Update user status
    user.status = SubscriptionStatus.ACTIVE
    user.subscription_end_at = subscription.end_date
    user.grace_period_end = None
    
    await session.commit()
    await session.refresh(subscription)
    
    return subscription


async def create_subscription(
    session: AsyncSession,
    user: User,
    tariff: Tariff,
    payment_method: str,
    is_recurring: bool = False
) -> Subscription:
    """
    Create a new subscription for user.
    
    Args:
        session: Database session
        user: User instance
        tariff: Tariff instance
        payment_method: Payment method ('card' or 'crypto')
        is_recurring: Whether subscription auto-renews
        
    Returns:
        Created Subscription instance
    """
    now = datetime.now()
    end_date = now + timedelta(days=30 * tariff.duration_months)
    
    subscription = Subscription(
        user_id=user.id,
        tariff_id=tariff.id,
        start_date=now,
        end_date=end_date,
        payment_method=payment_method,
        is_recurring=is_recurring
    )
    
    # Update user status
    user.status = SubscriptionStatus.ACTIVE
    user.subscription_end_at = end_date
    user.grace_period_end = None
    
    session.add(subscription)
    await session.commit()
    await session.refresh(subscription)
    
    return subscription

