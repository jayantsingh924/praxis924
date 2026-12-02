"""add active_seconds to user_sessions

Session duration was being derived as (last_seen_at - login_at), which
silently included any gap where the tab was hidden/idle but a later heartbeat
still arrived (last_seen_at just jumps to "now"). active_seconds is instead
accumulated heartbeat-by-heartbeat with the same cap already used for
per-lesson time, so it reflects real active time regardless of idle gaps.

Revision ID: 0004_session_active_seconds
Revises: 0003_profile_fields
Create Date: 2026-07-08
"""
from alembic import op
import sqlalchemy as sa

revision = "0004_session_active_seconds"
down_revision = "0003_profile_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "user_sessions",
        sa.Column("active_seconds", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    op.drop_column("user_sessions", "active_seconds")
