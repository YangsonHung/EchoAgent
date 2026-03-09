from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from forvix.common.utils import utc_now
from forvix.db.base import Base


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "platform",
            "remote_conversation_id",
            name="uq_conversations_user_platform_remote",
        ),
        Index("ix_conversations_user_last_message_at", "user_id", "last_message_at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    platform_connection_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("platform_connections.id", ondelete="SET NULL"),
        nullable=True,
    )
    platform: Mapped[str] = mapped_column(String(length=32), nullable=False)
    remote_conversation_id: Mapped[str] = mapped_column(String(length=255), nullable=False)
    title: Mapped[str | None] = mapped_column(String(length=255), nullable=True)
    last_message_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        server_default=func.now(),
    )
    last_remote_cursor: Mapped[str | None] = mapped_column(String(length=255), nullable=True)
    sync_mode: Mapped[str] = mapped_column(
        String(length=32),
        nullable=False,
        default="incremental",
        server_default="incremental",
    )
    status: Mapped[str] = mapped_column(
        String(length=32),
        nullable=False,
        default="active",
        server_default="active",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
        server_default=func.now(),
    )

    user = relationship("User")
    platform_connection = relationship("PlatformConnection")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")
