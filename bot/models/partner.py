"""Partner and Referral models"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from bot.models import Base

if TYPE_CHECKING:
    from bot.models.subscription import Subscription
    from bot.models.user import User
    from bot.models.withdrawal import PartnerWithdrawal


class Partner(Base):
    """
    Represents a partner account in the referral program.
    
    Partners earn 20% commission on referred subscriptions.
    """
    
    __tablename__ = "partners"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Foreign key to user
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), unique=True, nullable=False
    )
    
    # Referral code (unique, URL-safe)
    referral_code: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True
    )
    
    # Statistics
    total_referrals: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_earned_rub: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    available_balance_rub: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    # Timestamp
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="partner")
    referrals: Mapped[list["Referral"]] = relationship(
        "Referral", back_populates="partner", lazy="selectin"
    )
    withdrawals: Mapped[list["PartnerWithdrawal"]] = relationship(
        "PartnerWithdrawal", back_populates="partner", lazy="selectin"
    )
    
    def __repr__(self) -> str:
        return f"<Partner(id={self.id}, user_id={self.user_id}, referral_code={self.referral_code})>"


class Referral(Base):
    """
    Tracks referral relationships and commission attribution.
    
    Prevents self-referral: partner_id != referred_user_id
    """
    
    __tablename__ = "referrals"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Foreign keys
    partner_id: Mapped[int] = mapped_column(
        ForeignKey("partners.id"), nullable=False, index=True
    )
    referred_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )
    subscription_id: Mapped[int | None] = mapped_column(
        ForeignKey("subscriptions.id")
    )
    
    # Commission details
    commission_rub: Mapped[int] = mapped_column(Integer, nullable=False)
    commission_rate: Mapped[float] = mapped_column(Float, nullable=False)
    
    # Timestamp
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    
    # Relationships
    partner: Mapped["Partner"] = relationship("Partner", back_populates="referrals")
    referred_user: Mapped["User"] = relationship(
        "User", foreign_keys=[referred_user_id], back_populates="referrals_made"
    )
    subscription: Mapped["Subscription"] = relationship("Subscription")
    
    def __repr__(self) -> str:
        return f"<Referral(id={self.id}, partner_id={self.partner_id}, commission={self.commission_rub})>"

