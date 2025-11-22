"""User model"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, DateTime, Enum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from bot.models import Base
from bot.models.enums import SubscriptionStatus

if TYPE_CHECKING:
    from bot.models.partner import Partner, Referral
    from bot.models.payment import Payment
    from bot.models.subscription import Subscription


class User(Base):
    """
    Represents a bot user with subscription and partner status.
    
    Status transitions:
    - guest -> active (first purchase)
    - active -> grace_period (payment failed)
    - active -> expired (subscription ended)
    - grace_period -> active (payment recovered)
    - grace_period -> expired (grace period ended)
    - expired -> active (renewed subscription)
    """
    
    __tablename__ = "users"
    
    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Telegram user data
    telegram_id: Mapped[int] = mapped_column(
        BigInteger, unique=True, nullable=False, index=True
    )
    username: Mapped[str | None] = mapped_column(String(255))
    
    # Subscription status
    status: Mapped[SubscriptionStatus] = mapped_column(
        Enum(SubscriptionStatus),
        nullable=False,
        default=SubscriptionStatus.GUEST,
        index=True
    )
    subscription_end_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), index=True
    )
    grace_period_end: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), index=True
    )
    
    # Payment profile for recurring billing
    payment_profile_id: Mapped[str | None] = mapped_column(String(255))
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
    
    # Relationships
    subscriptions: Mapped[list["Subscription"]] = relationship(
        "Subscription", back_populates="user", lazy="selectin"
    )
    payments: Mapped[list["Payment"]] = relationship(
        "Payment", back_populates="user", lazy="selectin"
    )
    partner: Mapped["Partner"] = relationship(
        "Partner", back_populates="user", uselist=False, lazy="selectin"
    )
    referrals_made: Mapped[list["Referral"]] = relationship(
        "Referral",
        foreign_keys="[Referral.referred_user_id]",
        back_populates="referred_user",
        lazy="selectin"
    )
    
    def __repr__(self) -> str:
        return f"<User(id={self.id}, telegram_id={self.telegram_id}, status={self.status.value})>"

