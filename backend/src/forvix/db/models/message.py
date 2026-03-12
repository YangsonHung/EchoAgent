from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from forvix.common.utils import utc_now
from forvix.db.base import Base


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        UniqueConstraint(
            "conversation_id",
            "remote_message_id",
            name="uq_messages_conversation_remote_message_id",
        ),
        UniqueConstraint(
            "conversation_id",
            "message_fingerprint",
            name="uq_messages_conversation_fingerprint",
        ),
        Index("ix_messages_conversation_occurred_at", "conversation_id", "occurred_at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    conversation_id: Mapped[UUID] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
    )
    remote_message_id: Mapped[str | None] = mapped_column(String(length=255), nullable=True)
    message_fingerprint: Mapped[str] = mapped_column(String(length=255), nullable=False)
    sender_type: Mapped[str] = mapped_column(String(length=32), nullable=False)
    role: Mapped[str] = mapped_column(String(length=32), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    raw_payload: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(
        String(length=32),
        nullable=False,
        default="received",
        server_default="received",
    )
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        server_default=func.now(),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        server_default=func.now(),
    )

    conversation = relationship("Conversation", back_populates="messages")
