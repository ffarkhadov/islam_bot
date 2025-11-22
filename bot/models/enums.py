"""Enum definitions for database models"""

from enum import Enum as PyEnum


class SubscriptionStatus(str, PyEnum):
    """User subscription status"""
    GUEST = "guest"
    ACTIVE = "active"
    GRACE_PERIOD = "grace_period"
    EXPIRED = "expired"


class PaymentMethod(str, PyEnum):
    """Payment method type"""
    CARD = "card"
    CRYPTO = "crypto"


class PaymentStatus(str, PyEnum):
    """Payment transaction status"""
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"


class WithdrawalStatus(str, PyEnum):
    """Partner withdrawal request status"""
    NEW = "new"
    APPROVED = "approved"
    REJECTED = "rejected"


class BroadcastSegment(str, PyEnum):
    """Target user segment for broadcasts"""
    ALL = "all"
    ACTIVE_SUBSCRIBERS = "active_subscribers"
    NON_SUBSCRIBERS = "non_subscribers"
    EXPIRED_ONLY = "expired_only"
    NEVER_PAID = "never_paid"


class BroadcastStatus(str, PyEnum):
    """Broadcast message status"""
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    SENDING = "sending"
    COMPLETED = "completed"

