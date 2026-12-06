"""plans 2.0: ideas, polls, tasks, emoji, themes

Revision ID: 8f2b7c1d4a90
Revises: c43a5ad00204
Create Date: 2026-12-06 12:00:00.000000

"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "8f2b7c1d4a90"
down_revision: str | None = "c43a5ad00204"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("theme", sa.String(length=8), nullable=False, server_default="system"),
    )
    op.add_column(
        "users",
        sa.Column(
            "reminders_enabled",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
    )

    op.add_column(
        "circles",
        sa.Column("emoji", sa.String(length=16), nullable=False, server_default="👥"),
    )

    op.add_column(
        "events",
        sa.Column("emoji", sa.String(length=16), nullable=False, server_default="✨"),
    )
    op.add_column(
        "events", sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "events",
        sa.Column("status", sa.String(length=16), nullable=False, server_default="planned"),
    )
    op.alter_column(
        "events", "starts_at", existing_type=sa.DateTime(timezone=True), nullable=True
    )

    op.create_table(
        "event_date_options",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "event_id", "starts_at", name="uq_date_option_event_start"
        ),
    )
    op.create_index(
        op.f("ix_event_date_options_event_id"),
        "event_date_options",
        ["event_id"],
        unique=False,
    )

    op.create_table(
        "date_votes",
        sa.Column("option_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["option_id"], ["event_date_options.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("option_id", "user_id"),
    )
    op.create_index(
        op.f("ix_date_votes_user_id"), "date_votes", ["user_id"], unique=False
    )

    op.create_table(
        "event_tasks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("done", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_tasks_event_position", "event_tasks", ["event_id", "position"], unique=False
    )
    op.create_index(
        op.f("ix_event_tasks_event_id"), "event_tasks", ["event_id"], unique=False
    )

    op.create_table(
        "ideas",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("circle_id", sa.Uuid(), nullable=True),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("note", sa.String(length=300), nullable=True),
        sa.Column("emoji", sa.String(length=16), nullable=False, server_default="✨"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["circle_id"], ["circles.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_ideas_circle_id"), "ideas", ["circle_id"], unique=False)
    op.create_index(op.f("ix_ideas_owner_id"), "ideas", ["owner_id"], unique=False)

    op.create_table(
        "idea_likes",
        sa.Column("idea_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["idea_id"], ["ideas.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("idea_id", "user_id"),
    )
    op.create_index(
        op.f("ix_idea_likes_user_id"), "idea_likes", ["user_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_idea_likes_user_id"), table_name="idea_likes")
    op.drop_table("idea_likes")
    op.drop_index(op.f("ix_ideas_owner_id"), table_name="ideas")
    op.drop_index(op.f("ix_ideas_circle_id"), table_name="ideas")
    op.drop_table("ideas")
    op.drop_index(op.f("ix_event_tasks_event_id"), table_name="event_tasks")
    op.drop_index("ix_tasks_event_position", table_name="event_tasks")
    op.drop_table("event_tasks")
    op.drop_index(op.f("ix_date_votes_user_id"), table_name="date_votes")
    op.drop_table("date_votes")
    op.drop_index(
        op.f("ix_event_date_options_event_id"), table_name="event_date_options"
    )
    op.drop_table("event_date_options")
    op.alter_column(
        "events", "starts_at", existing_type=sa.DateTime(timezone=True), nullable=False
    )
    op.drop_column("events", "status")
    op.drop_column("events", "ends_at")
    op.drop_column("events", "emoji")
    op.drop_column("circles", "emoji")
    op.drop_column("users", "reminders_enabled")
    op.drop_column("users", "theme")
