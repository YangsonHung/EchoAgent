from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from forvix.common.utils import utc_now
from forvix.db.base import Base


class ReplyJob(Base):
    __tablename__ = "reply_jobs"
    __table_args__ = (
        Index("ix_reply_jobs_conversation_status", "conversation_id", "status"),
        Index("ix_reply_jobs_trigger_message_id", "trigger_message_id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    conversation_id: Mapped[UUID] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
    )
    trigger_message_id: Mapped[UUID] = mapped_column(
        ForeignKey("messages.id", ondelete="CASCADE"),
        nullable=False,
    )
    mode: Mapped[str] = mapped_column(String(length=32), nullable=False, default="auto")
    status: Mapped[str] = mapped_column(
        String(length=32),
        nullable=False,
        default="queued",
        server_default="queued",
    )
    model_key: Mapped[str] = mapped_column(String(length=120), nullable=False)
    prompt_snapshot: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="",
        server_default="",
    )
    response_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(length=120), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        server_default=func.now(),
    )

    conversation = relationship("Conversation")
    trigger_message = relationship("Message")
