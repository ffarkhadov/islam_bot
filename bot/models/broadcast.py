"""Broadcast model"""

from datetime import datetime

from sqlalchemy import DateTime, Enum, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from bot.models import Base
from bot.models.enums import BroadcastSegment, BroadcastStatus


class Broadcast(Base):
    """
    Admin message broadcasts to user segments.
    
    Scheduled broadcasts are executed by APScheduler when scheduled_time arrives.
    """
    
    __tablename__ = "broadcasts"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Broadcast content
    message_text: Mapped[str | None] = mapped_column(Text)
    media_file_id: Mapped[str | None] = mapped_column(String(255))
    
    # Target and status
    target_segment: Mapped[BroadcastSegment] = mapped_column(
        Enum(BroadcastSegment), nullable=False
    )
    status: Mapped[BroadcastStatus] = mapped_column(
        Enum(BroadcastStatus),
        nullable=False,
        default=BroadcastStatus.DRAFT,
        index=True
    )
    
    # Scheduling
    scheduled_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), index=True
    )
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    recipient_count: Mapped[int | None] = mapped_column(Integer)
    
    # Admin metadata
    created_by_admin_id: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    
    def __repr__(self) -> str:
        return f"<Broadcast(id={self.id}, segment={self.target_segment.value}, status={self.status.value})>"

