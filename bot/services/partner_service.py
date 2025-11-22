"""Partner program service"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.models import Partner, Payment, Referral, User
from bot.models.withdrawal import PartnerWithdrawal
from bot.models.enums import WithdrawalStatus


async def create_partner(session: AsyncSession, user_id: int) -> Partner:
    """
    Create a new partner account.
    
    Args:
        session: Database session
        user_id: User's ID (not Telegram ID)
        
    Returns:
        Created Partner instance
    """
    # Generate unique referral code
    referral_code = str(uuid.uuid4())[:8].upper()
    
    # Ensure code is unique
    while True:
        result = await session.execute(
            select(Partner).where(Partner.referral_code == referral_code)
        )
        if not result.scalar_one_or_none():
            break
        referral_code = str(uuid.uuid4())[:8].upper()
    
    partner = Partner(
        user_id=user_id,
        referral_code=referral_code,
        total_referrals=0,
        total_earned_rub=0,
        available_balance_rub=0
    )
    
    session.add(partner)
    await session.commit()
    await session.refresh(partner)
    
    return partner


async def get_partner_by_user_id(
    session: AsyncSession, user_id: int
) -> Partner | None:
    """
    Get partner by user ID.
    
    Args:
        session: Database session
        user_id: User's ID (not Telegram ID)
        
    Returns:
        Partner instance or None
    """
    result = await session.execute(
        select(Partner).where(Partner.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def get_partner_by_referral_code(
    session: AsyncSession, code: str
) -> Partner | None:
    """
    Get partner by referral code.
    
    Args:
        session: Database session
        code: Referral code
        
    Returns:
        Partner instance or None
    """
    result = await session.execute(
        select(Partner).where(Partner.referral_code == code)
    )
    return result.scalar_one_or_none()


async def credit_partner_commission(
    session: AsyncSession,
    payment: Payment,
    partner: Partner,
    commission_rate: float = 0.20
) -> Referral:
    """
    Credit commission to partner for referred payment.
    
    Args:
        session: Database session
        payment: Payment instance
        partner: Partner instance
        commission_rate: Commission rate (default 20%)
        
    Returns:
        Created Referral instance
        
    Raises:
        ValueError: If trying to credit self-referral
    """
    # Prevent self-referral
    if partner.user_id == payment.user_id:
        raise ValueError("Self-referral not allowed")
    
    # Calculate commission
    commission_rub = int(payment.amount_rub * commission_rate)
    
    # Create referral record
    referral = Referral(
        partner_id=partner.id,
        referred_user_id=payment.user_id,
        subscription_id=payment.subscription_id,
        commission_rub=commission_rub,
        commission_rate=commission_rate
    )
    
    # Update partner balances
    partner.total_referrals += 1
    partner.total_earned_rub += commission_rub
    partner.available_balance_rub += commission_rub
    
    session.add(referral)
    await session.commit()
    await session.refresh(referral)
    
    return referral


async def create_withdrawal_request(
    session: AsyncSession,
    partner_id: int,
    amount_rub: int,
    payment_details: str
) -> PartnerWithdrawal:
    """
    Create partner withdrawal request.
    
    Args:
        session: Database session
        partner_id: Partner ID
        amount_rub: Amount to withdraw
        payment_details: Payment details (card number, crypto address, etc.)
        
    Returns:
        Created PartnerWithdrawal instance
        
    Raises:
        ValueError: If insufficient balance
    """
    # Get partner
    result = await session.execute(
        select(Partner).where(Partner.id == partner_id)
    )
    partner = result.scalar_one_or_none()
    
    if not partner:
        raise ValueError("Partner not found")
    
    if partner.available_balance_rub < amount_rub:
        raise ValueError(
            f"Insufficient balance. Available: {partner.available_balance_rub} rub"
        )
    
    # Create withdrawal request
    withdrawal = PartnerWithdrawal(
        partner_id=partner_id,
        amount_rub=amount_rub,
        payment_details=payment_details,
        status=WithdrawalStatus.NEW
    )
    
    session.add(withdrawal)
    await session.commit()
    await session.refresh(withdrawal)
    
    return withdrawal


async def get_partner_referrals(
    session: AsyncSession, partner_id: int
) -> list[Referral]:
    """
    Get all referrals for a partner.
    
    Args:
        session: Database session
        partner_id: Partner ID
        
    Returns:
        List of Referral instances
    """
    result = await session.execute(
        select(Referral)
        .where(Referral.partner_id == partner_id)
        .order_by(Referral.created_at.desc())
    )
    return list(result.scalars().all())

