"""add unique constraint for remote message id

Revision ID: 202603121120
Revises: 202603091300
Create Date: 2026-03-12 11:20:00.000000
"""

from collections.abc import Sequence

from alembic import op

revision: str = "202603121120"
down_revision: str | None = "202603091300"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_messages_conversation_remote_message_id",
        "messages",
        ["conversation_id", "remote_message_id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_messages_conversation_remote_message_id",
        "messages",
        type_="unique",
    )
