"""Database models"""

from sqlalchemy.orm import declarative_base

Base = declarative_base()

# Import all models to ensure they're registered with Base
from bot.models.activation import ActivationLink
from bot.models.broadcast import Broadcast
from bot.models.enums import (
    BroadcastSegment,
    BroadcastStatus,
    PaymentMethod,
    PaymentStatus,
    SubscriptionStatus,
    WithdrawalStatus,
)
from bot.models.partner import Partner, Referral
from bot.models.payment import Payment
from bot.models.subscription import Subscription, Tariff
from bot.models.user import User
from bot.models.withdrawal import PartnerWithdrawal

__all__ = [
    "Base",
    "User",
    "Tariff",
    "Subscription",
    "Payment",
    "Partner",
    "Referral",
    "PartnerWithdrawal",
    "ActivationLink",
    "Broadcast",
    "SubscriptionStatus",
    "PaymentMethod",
    "PaymentStatus",
    "WithdrawalStatus",
    "BroadcastSegment",
    "BroadcastStatus",
]

