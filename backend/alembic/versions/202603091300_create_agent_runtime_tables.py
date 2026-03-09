"""create agent runtime tables

Revision ID: 202603091300
Revises: 202603072200
Create Date: 2026-03-09 13:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "202603091300"
down_revision: str | None = "202603072200"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "agent_profiles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("persona_prompt", sa.Text(), nullable=False, server_default=""),
        sa.Column("style_prompt", sa.Text(), nullable=False, server_default=""),
        sa.Column("preset_name", sa.String(length=120), nullable=True),
        sa.Column("active_platform", sa.String(length=32), nullable=False, server_default="wechat"),
        sa.Column("auto_reply_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "default_model_key",
            sa.String(length=120),
            nullable=False,
            server_default="reply-primary",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
    )
    op.create_table(
        "platform_connections",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("platform", sa.String(length=32), nullable=False),
        sa.Column("rpc_base_url", sa.String(length=512), nullable=False),
        sa.Column("rpc_auth_type", sa.String(length=32), nullable=False, server_default="bearer"),
        sa.Column("rpc_auth_secret_ref", sa.String(length=255), nullable=False),
        sa.Column("sync_mode", sa.String(length=32), nullable=False, server_default="incremental"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_platform_connections_user_platform",
        "platform_connections",
        ["user_id", "platform"],
        unique=False,
    )
    op.create_table(
        "llm_configs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("model_key", sa.String(length=120), nullable=False),
        sa.Column("provider", sa.String(length=64), nullable=False),
        sa.Column("model_name", sa.String(length=255), nullable=False),
        sa.Column("api_base", sa.String(length=512), nullable=True),
        sa.Column("api_key_ref", sa.String(length=255), nullable=False),
        sa.Column("temperature", sa.Float(), nullable=False, server_default="0.7"),
        sa.Column("max_tokens", sa.Integer(), nullable=True),
        sa.Column("streaming_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("fallback_model_key", sa.String(length=120), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("model_key", name="uq_llm_configs_model_key"),
    )
    op.create_table(
        "conversations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("platform_connection_id", sa.Uuid(), nullable=True),
        sa.Column("platform", sa.String(length=32), nullable=False),
        sa.Column("remote_conversation_id", sa.String(length=255), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=True),
        sa.Column(
            "last_message_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("last_remote_cursor", sa.String(length=255), nullable=True),
        sa.Column("sync_mode", sa.String(length=32), nullable=False, server_default="incremental"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="active"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(["platform_connection_id"], ["platform_connections.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "platform",
            "remote_conversation_id",
            name="uq_conversations_user_platform_remote",
        ),
    )
    op.create_index(
        "ix_conversations_user_last_message_at",
        "conversations",
        ["user_id", "last_message_at"],
        unique=False,
    )
    op.create_table(
        "messages",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("remote_message_id", sa.String(length=255), nullable=True),
        sa.Column("message_fingerprint", sa.String(length=255), nullable=False),
        sa.Column("sender_type", sa.String(length=32), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("raw_payload", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="received"),
        sa.Column(
            "occurred_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(["conversation_id"], ["conversations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "conversation_id",
            "message_fingerprint",
            name="uq_messages_conversation_fingerprint",
        ),
    )
    op.create_index(
        "ix_messages_conversation_occurred_at",
        "messages",
        ["conversation_id", "occurred_at"],
        unique=False,
    )
    op.create_table(
        "reply_jobs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("trigger_message_id", sa.Uuid(), nullable=False),
        sa.Column("mode", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="queued"),
        sa.Column("model_key", sa.String(length=120), nullable=False),
        sa.Column("prompt_snapshot", sa.Text(), nullable=False, server_default=""),
        sa.Column("response_text", sa.Text(), nullable=True),
        sa.Column("error_code", sa.String(length=120), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(["conversation_id"], ["conversations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["trigger_message_id"], ["messages.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_reply_jobs_conversation_status",
        "reply_jobs",
        ["conversation_id", "status"],
        unique=False,
    )
    op.create_index(
        "ix_reply_jobs_trigger_message_id",
        "reply_jobs",
        ["trigger_message_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_reply_jobs_trigger_message_id", table_name="reply_jobs")
    op.drop_index("ix_reply_jobs_conversation_status", table_name="reply_jobs")
    op.drop_table("reply_jobs")
    op.drop_index("ix_messages_conversation_occurred_at", table_name="messages")
    op.drop_table("messages")
    op.drop_index("ix_conversations_user_last_message_at", table_name="conversations")
    op.drop_table("conversations")
    op.drop_table("llm_configs")
    op.drop_index("ix_platform_connections_user_platform", table_name="platform_connections")
    op.drop_table("platform_connections")
    op.drop_table("agent_profiles")
