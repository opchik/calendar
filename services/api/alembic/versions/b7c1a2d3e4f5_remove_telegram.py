"""remove telegram auth and reminders

Revision ID: b7c1a2d3e4f5
Revises: 8f2b7c1d4a90
Create Date: 2026-12-10 10:00:00.000000

"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b7c1a2d3e4f5"
down_revision: str | None = "8f2b7c1d4a90"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_index(op.f("ix_reminder_logs_user_id"), table_name="reminder_logs")
    op.drop_index(op.f("ix_reminder_logs_event_id"), table_name="reminder_logs")
    op.drop_table("reminder_logs")

    op.drop_index(op.f("ix_users_telegram_id"), table_name="users")
    op.drop_column("users", "telegram_id")


def downgrade() -> None:
    op.add_column("users", sa.Column("telegram_id", sa.BigInteger(), nullable=True))
    op.create_index(
        op.f("ix_users_telegram_id"), "users", ["telegram_id"], unique=True
    )

    op.create_table(
        "reminder_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=8), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_id", "user_id", "kind", name="uq_reminder_log"),
    )
    op.create_index(
        op.f("ix_reminder_logs_event_id"), "reminder_logs", ["event_id"], unique=False
    )
    op.create_index(
        op.f("ix_reminder_logs_user_id"), "reminder_logs", ["user_id"], unique=False
    )
