from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from forvix.common.utils import utc_now
from forvix.db.base import Base


class AgentProfile(Base):
    __tablename__ = "agent_profiles"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    persona_prompt: Mapped[str] = mapped_column(Text, default="", server_default="")
    style_prompt: Mapped[str] = mapped_column(Text, default="", server_default="")
    preset_name: Mapped[str | None] = mapped_column(String(length=120), nullable=True)
    active_platform: Mapped[str] = mapped_column(
        String(length=32),
        default="wechat",
        server_default="wechat",
    )
    auto_reply_enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="true",
    )
    default_model_key: Mapped[str] = mapped_column(
        String(length=120),
        default="reply-primary",
        server_default="reply-primary",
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
