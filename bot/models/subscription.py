"""Subscription and Tariff models"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from bot.models import Base
from bot.models.enums import PaymentMethod

if TYPE_CHECKING:
    from bot.models.payment import Payment
    from bot.models.user import User


class Tariff(Base):
    """
    Subscription pricing tier.
    
    Initial data (to be inserted via migration):
    - 1 month – 1500 rub
    - 6 months – 8000 rub
    - 12 months – 10000 rub
    """
    
    __tablename__ = "tariffs"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    duration_months: Mapped[int] = mapped_column(Integer, nullable=False)
    price_rub: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    
    # Relationships
    subscriptions: Mapped[list["Subscription"]] = relationship(
        "Subscription", back_populates="tariff", lazy="selectin"
    )
    
    def __repr__(self) -> str:
        return f"<Tariff(id={self.id}, name={self.name}, price={self.price_rub})>"


class Subscription(Base):
    """
    Represents a subscription period for a user.
    
    A user can have multiple subscriptions (history), but only one
    with end_date > now() should be active.
    """
    
    __tablename__ = "subscriptions"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Foreign keys
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )
    tariff_id: Mapped[int] = mapped_column(
        ForeignKey("tariffs.id"), nullable=False
    )
    
    # Subscription period
    start_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    end_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    
    # Payment details
    payment_method: Mapped[PaymentMethod] = mapped_column(
        Enum(PaymentMethod), nullable=False
    )
    is_recurring: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="subscriptions")
    tariff: Mapped["Tariff"] = relationship("Tariff", back_populates="subscriptions")
    payments: Mapped[list["Payment"]] = relationship(
        "Payment", back_populates="subscription", lazy="selectin"
    )
    
    def __repr__(self) -> str:
        return f"<Subscription(id={self.id}, user_id={self.user_id}, end_date={self.end_date})>"

