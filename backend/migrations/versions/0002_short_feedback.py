"""Persist feedback for each account and comparison profile."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "short_feedback",
        sa.Column(
            "user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("profile", sa.String(12), primary_key=True),
        sa.Column("short_id", sa.String(11), primary_key=True),
        sa.Column("action", sa.String(4), nullable=False),
        sa.CheckConstraint("profile IN ('personal', 'comparison')", name="profile"),
        sa.CheckConstraint("action IN ('save', 'skip')", name="action"),
    )


def downgrade() -> None:
    op.drop_table("short_feedback")
