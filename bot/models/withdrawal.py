"""Partner withdrawal model"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from bot.models import Base
from bot.models.enums import WithdrawalStatus

if TYPE_CHECKING:
    from bot.models.partner import Partner


class PartnerWithdrawal(Base):
    """
    Tracks partner payout requests and approval workflow.
    
    Status transitions: new -> approved OR new -> rejected (no reversals)
    """
    
    __tablename__ = "partner_withdrawals"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Foreign key
    partner_id: Mapped[int] = mapped_column(
        ForeignKey("partners.id"), nullable=False, index=True
    )
    
    # Withdrawal details
    amount_rub: Mapped[int] = mapped_column(Integer, nullable=False)
    payment_details: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Status and admin processing
    status: Mapped[WithdrawalStatus] = mapped_column(
        Enum(WithdrawalStatus),
        nullable=False,
        default=WithdrawalStatus.NEW,
        index=True
    )
    admin_notes: Mapped[str | None] = mapped_column(Text)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    processed_by_admin_id: Mapped[int | None] = mapped_column(Integer)
    
    # Relationships
    partner: Mapped["Partner"] = relationship("Partner", back_populates="withdrawals")
    
    def __repr__(self) -> str:
        return f"<PartnerWithdrawal(id={self.id}, partner_id={self.partner_id}, amount={self.amount_rub}, status={self.status.value})>"

