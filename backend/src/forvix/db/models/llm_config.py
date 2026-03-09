from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, Float, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from forvix.common.utils import utc_now
from forvix.db.base import Base


class LLMConfig(Base):
    __tablename__ = "llm_configs"
    __table_args__ = (UniqueConstraint("model_key", name="uq_llm_configs_model_key"),)

    id: Mapped[UUID] = mapped_column(primary_key=True)
    model_key: Mapped[str] = mapped_column(String(length=120), nullable=False)
    provider: Mapped[str] = mapped_column(String(length=64), nullable=False)
    model_name: Mapped[str] = mapped_column(String(length=255), nullable=False)
    api_base: Mapped[str | None] = mapped_column(String(length=512), nullable=True)
    api_key_ref: Mapped[str] = mapped_column(String(length=255), nullable=False)
    temperature: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.7,
        server_default="0.7",
    )
    max_tokens: Mapped[int | None] = mapped_column(nullable=True)
    streaming_enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )
    fallback_model_key: Mapped[str | None] = mapped_column(String(length=120), nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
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
