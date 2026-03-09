from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from forvix.common.utils import utc_now
from forvix.db.base import Base


class PlatformConnection(Base):
    __tablename__ = "platform_connections"
    __table_args__ = (Index("ix_platform_connections_user_platform", "user_id", "platform"),)

    id: Mapped[UUID] = mapped_column(primary_key=True)
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    platform: Mapped[str] = mapped_column(String(length=32), nullable=False)
    rpc_base_url: Mapped[str] = mapped_column(String(length=512), nullable=False)
    rpc_auth_type: Mapped[str] = mapped_column(
        String(length=32),
        nullable=False,
        default="bearer",
        server_default="bearer",
    )
    rpc_auth_secret_ref: Mapped[str] = mapped_column(String(length=255), nullable=False)
    sync_mode: Mapped[str] = mapped_column(
        String(length=32),
        nullable=False,
        default="incremental",
        server_default="incremental",
    )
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

    user = relationship("User")
