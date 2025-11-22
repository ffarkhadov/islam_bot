"""Payment model"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from bot.models import Base
from bot.models.enums import PaymentMethod, PaymentStatus

if TYPE_CHECKING:
    from bot.models.subscription import Subscription
    from bot.models.user import User


class Payment(Base):
    """
    Records payment transactions with idempotency protection.
    
    idempotency_key ensures duplicate webhooks don't create multiple subscriptions.
    """
    
    __tablename__ = "payments"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Idempotency
    idempotency_key: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )
    
    # Foreign keys
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )
    subscription_id: Mapped[int | None] = mapped_column(
        ForeignKey("subscriptions.id")
    )
    
    # Payment details
    amount_rub: Mapped[int] = mapped_column(Integer, nullable=False)
    payment_method: Mapped[PaymentMethod] = mapped_column(
        Enum(PaymentMethod), nullable=False
    )
    payment_profile_id: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[PaymentStatus] = mapped_column(
        Enum(PaymentStatus), nullable=False
    )
    
    # Referral attribution
    referral_code: Mapped[str | None] = mapped_column(String(50), index=True)
    partner_commission_rub: Mapped[int | None] = mapped_column(Integer)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="payments")
    subscription: Mapped["Subscription"] = relationship(
        "Subscription", back_populates="payments"
    )
    
    def __repr__(self) -> str:
        return f"<Payment(id={self.id}, amount={self.amount_rub}, status={self.status.value})>"

