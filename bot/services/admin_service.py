"""Admin service for statistics, broadcasts, and administrative operations"""

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import select, func, and_, extract
from sqlalchemy.ext.asyncio import AsyncSession
from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError

from bot.models.user import User
from bot.models.payment import Payment, PaymentStatus
from bot.models.partner import Partner
from bot.models.withdrawal import PartnerWithdrawal, WithdrawalStatus
from bot.models.activation import ActivationLink
from bot.models.broadcast import Broadcast, BroadcastStatus, BroadcastSegment
from bot.models.subscription import Subscription
from bot.models.enums import SubscriptionStatus


async def get_bot_statistics(session: AsyncSession) -> dict:
    """
    Get comprehensive bot statistics for admin dashboard.
    
    Returns dictionary with user counts, revenue metrics, and partner stats.
    """
    # User counts by status
    user_counts_query = (
        select(
            User.status,
            func.count(User.id).label('count')
        )
        .group_by(User.status)
    )
    user_counts_result = await session.execute(user_counts_query)
    user_counts = {row.status.value: row.count for row in user_counts_result}
    
    total_users = sum(user_counts.values())
    active_count = user_counts.get('active', 0)
    expired_count = user_counts.get('expired', 0)
    guest_count = user_counts.get('guest', 0)
    
    # Total revenue
    total_revenue_query = (
        select(func.sum(Payment.amount_rub))
        .where(Payment.status == PaymentStatus.SUCCESS)
    )
    total_revenue_result = await session.execute(total_revenue_query)
    total_revenue_rub = total_revenue_result.scalar() or 0
    
    # Monthly revenue (current month)
    current_month = datetime.now().month
    current_year = datetime.now().year
    monthly_revenue_query = (
        select(func.sum(Payment.amount_rub))
        .where(
            and_(
                Payment.status == PaymentStatus.SUCCESS,
                extract('month', Payment.created_at) == current_month,
                extract('year', Payment.created_at) == current_year
            )
        )
    )
    monthly_revenue_result = await session.execute(monthly_revenue_query)
    monthly_revenue_rub = monthly_revenue_result.scalar() or 0
    
    # Average payment
    avg_payment_query = (
        select(func.avg(Payment.amount_rub))
        .where(Payment.status == PaymentStatus.SUCCESS)
    )
    avg_payment_result = await session.execute(avg_payment_query)
    avg_payment_rub = int(avg_payment_result.scalar() or 0)
    
    # Partner statistics
    partner_count_query = select(func.count(Partner.id))
    partner_count_result = await session.execute(partner_count_query)
    partner_count = partner_count_result.scalar() or 0
    
    referral_count_query = (
        select(func.sum(Partner.total_referrals))
    )
    referral_count_result = await session.execute(referral_count_query)
    referral_count = referral_count_result.scalar() or 0
    
    total_commissions_query = (
        select(func.sum(Payment.partner_commission_rub))
        .where(Payment.status == PaymentStatus.SUCCESS)
    )
    total_commissions_result = await session.execute(total_commissions_query)
    total_commissions_rub = total_commissions_result.scalar() or 0
    
    return {
        'total_users': total_users,
        'active_count': active_count,
        'expired_count': expired_count,
        'guest_count': guest_count,
        'total_revenue_rub': total_revenue_rub,
        'monthly_revenue_rub': monthly_revenue_rub,
        'avg_payment_rub': avg_payment_rub,
        'partner_count': partner_count,
        'referral_count': referral_count or 0,
        'total_commissions_rub': total_commissions_rub or 0,
        'timestamp': datetime.now().strftime('%d.%m.%Y %H:%M')
    }


async def get_users_by_segment(session: AsyncSession, segment: BroadcastSegment) -> list[User]:
    """
    Get users matching the specified broadcast segment.
    
    Args:
        session: Database session
        segment: Target user segment
    
    Returns:
        List of User objects matching the segment criteria
    """
    if segment == BroadcastSegment.ALL:
        query = select(User)
    elif segment == BroadcastSegment.ACTIVE_SUBSCRIBERS:
        query = select(User).where(User.status == SubscriptionStatus.ACTIVE)
    elif segment == BroadcastSegment.NON_SUBSCRIBERS:
        query = select(User).where(
            User.status.in_([SubscriptionStatus.GUEST, SubscriptionStatus.EXPIRED])
        )
    elif segment == BroadcastSegment.EXPIRED_ONLY:
        query = select(User).where(User.status == SubscriptionStatus.EXPIRED)
    elif segment == BroadcastSegment.NEVER_PAID:
        # Users with no successful payments
        subquery = select(Payment.user_id).where(Payment.status == PaymentStatus.SUCCESS).distinct()
        query = select(User).where(User.id.notin_(subquery))
    else:
        query = select(User)
    
    result = await session.execute(query)
    return list(result.scalars().all())


async def create_broadcast(
    session: AsyncSession,
    admin_id: int,
    message_text: Optional[str],
    media_file_id: Optional[str],
    segment: BroadcastSegment,
    scheduled_time: Optional[datetime] = None
) -> Broadcast:
    """
    Create a broadcast record.
    
    Args:
        session: Database session
        admin_id: Telegram ID of admin creating broadcast
        message_text: Text content of broadcast
        media_file_id: Telegram file_id for media attachment
        segment: Target user segment
        scheduled_time: Optional scheduled send time (None = immediate)
    
    Returns:
        Created Broadcast object
    """
    status = BroadcastStatus.SCHEDULED if scheduled_time else BroadcastStatus.DRAFT
    
    broadcast = Broadcast(
        message_text=message_text,
        media_file_id=media_file_id,
        target_segment=segment,
        status=status,
        scheduled_time=scheduled_time,
        created_by_admin_id=admin_id
    )
    
    session.add(broadcast)
    await session.commit()
    await session.refresh(broadcast)
    
    return broadcast


async def send_broadcast_messages(bot: Bot, session: AsyncSession, broadcast_id: int) -> dict:
    """
    Send broadcast messages to target users with rate limiting.
    
    Args:
        bot: Aiogram Bot instance
        session: Database session
        broadcast_id: ID of broadcast to send
    
    Returns:
        Dictionary with success/failure counts
    """
    # Get broadcast
    broadcast_query = select(Broadcast).where(Broadcast.id == broadcast_id)
    result = await session.execute(broadcast_query)
    broadcast = result.scalar_one_or_none()
    
    if not broadcast:
        raise ValueError(f"Broadcast {broadcast_id} not found")
    
    # Update status to sending
    broadcast.status = BroadcastStatus.SENDING
    await session.commit()
    
    # Get target users
    users = await get_users_by_segment(session, broadcast.target_segment)
    
    sent_count = 0
    failed_count = 0
    
    # Send messages with rate limiting
    import asyncio
    for user in users:
        try:
            if broadcast.media_file_id:
                # Send media with caption
                await bot.send_photo(
                    chat_id=user.telegram_id,
                    photo=broadcast.media_file_id,
                    caption=broadcast.message_text or ""
                )
            elif broadcast.message_text:
                # Send text only
                await bot.send_message(
                    chat_id=user.telegram_id,
                    text=broadcast.message_text
                )
            
            sent_count += 1
            
            # Rate limiting: 30 messages per second max
            await asyncio.sleep(0.034)  # ~30 msg/sec
            
        except (TelegramForbiddenError, TelegramBadRequest):
            # User blocked bot or chat not found
            failed_count += 1
            continue
        except Exception as e:
            # Log error but continue
            print(f"Error sending to user {user.telegram_id}: {e}")
            failed_count += 1
            continue
    
    # Update broadcast status
    broadcast.status = BroadcastStatus.COMPLETED
    broadcast.sent_at = datetime.now()
    broadcast.recipient_count = sent_count
    await session.commit()
    
    return {
        'sent': sent_count,
        'failed': failed_count,
        'total': len(users)
    }


async def create_activation_link(
    session: AsyncSession,
    admin_id: int,
    duration_months: int,
    max_activations: int,
    expiry_date: Optional[datetime] = None
) -> ActivationLink:
    """
    Generate a manual activation link for subscriptions.
    
    Args:
        session: Database session
        admin_id: Telegram ID of admin creating link
        duration_months: Subscription duration to grant (1, 6, or 12)
        max_activations: Maximum number of times link can be used
        expiry_date: Optional link expiration date
    
    Returns:
        Created ActivationLink object
    """
    # Generate unique activation code
    code = str(uuid.uuid4())
    
    activation_link = ActivationLink(
        code=code,
        max_activations=max_activations,
        current_activations=0,
        duration_months=duration_months,
        created_by_admin_id=admin_id,
        expiry_date=expiry_date
    )
    
    session.add(activation_link)
    await session.commit()
    await session.refresh(activation_link)
    
    return activation_link


async def activate_subscription_by_code(
    session: AsyncSession,
    user: User,
    code: str
) -> bool:
    """
    Activate subscription using activation code.
    
    Args:
        session: Database session
        user: User to activate subscription for
        code: Activation code from link
    
    Returns:
        True if activation successful, False otherwise
    """
    # Get activation link
    query = select(ActivationLink).where(ActivationLink.code == code)
    result = await session.execute(query)
    activation_link = result.scalar_one_or_none()
    
    if not activation_link:
        return False
    
    # Validate activation link
    if activation_link.current_activations >= activation_link.max_activations:
        return False
    
    if activation_link.expiry_date and activation_link.expiry_date < datetime.now():
        return False
    
    # Create subscription
    from dateutil.relativedelta import relativedelta
    start_date = datetime.now()
    end_date = start_date + relativedelta(months=activation_link.duration_months)
    
    # Update user status
    user.status = SubscriptionStatus.ACTIVE
    user.subscription_end_at = end_date
    
    # Increment activation count
    activation_link.current_activations += 1
    
    await session.commit()
    
    return True


async def get_pending_withdrawals(session: AsyncSession) -> list[PartnerWithdrawal]:
    """
    Get all pending withdrawal requests.
    
    Returns:
        List of PartnerWithdrawal objects with status='new'
    """
    query = (
        select(PartnerWithdrawal)
        .where(PartnerWithdrawal.status == WithdrawalStatus.NEW)
        .order_by(PartnerWithdrawal.created_at)
    )
    result = await session.execute(query)
    return list(result.scalars().all())


async def approve_withdrawal(
    session: AsyncSession,
    withdrawal_id: int,
    admin_id: int
) -> bool:
    """
    Approve a withdrawal request and deduct from partner balance.
    
    Args:
        session: Database session
        withdrawal_id: ID of withdrawal to approve
        admin_id: Telegram ID of admin approving
    
    Returns:
        True if successful, False if balance insufficient or already processed
    """
    # Get withdrawal with partner
    query = (
        select(PartnerWithdrawal)
        .where(PartnerWithdrawal.id == withdrawal_id)
    )
    result = await session.execute(query)
    withdrawal = result.scalar_one_or_none()
    
    if not withdrawal or withdrawal.status != WithdrawalStatus.NEW:
        return False
    
    # Get partner
    partner_query = select(Partner).where(Partner.id == withdrawal.partner_id)
    partner_result = await session.execute(partner_query)
    partner = partner_result.scalar_one_or_none()
    
    if not partner:
        return False
    
    # Check balance
    if partner.available_balance_rub < withdrawal.amount_rub:
        return False
    
    # Begin transaction
    async with session.begin_nested():
        # Update withdrawal status
        withdrawal.status = WithdrawalStatus.APPROVED
        withdrawal.processed_at = datetime.now()
        withdrawal.processed_by_admin_id = admin_id
        
        # Deduct from partner balance
        partner.available_balance_rub -= withdrawal.amount_rub
    
    await session.commit()
    return True


async def reject_withdrawal(
    session: AsyncSession,
    withdrawal_id: int,
    admin_id: int,
    reason: str
) -> bool:
    """
    Reject a withdrawal request with reason.
    
    Args:
        session: Database session
        withdrawal_id: ID of withdrawal to reject
        admin_id: Telegram ID of admin rejecting
        reason: Rejection reason
    
    Returns:
        True if successful, False if already processed
    """
    query = (
        select(PartnerWithdrawal)
        .where(PartnerWithdrawal.id == withdrawal_id)
    )
    result = await session.execute(query)
    withdrawal = result.scalar_one_or_none()
    
    if not withdrawal or withdrawal.status != WithdrawalStatus.NEW:
        return False
    
    withdrawal.status = WithdrawalStatus.REJECTED
    withdrawal.admin_notes = reason
    withdrawal.processed_at = datetime.now()
    withdrawal.processed_by_admin_id = admin_id
    
    await session.commit()
    return True

