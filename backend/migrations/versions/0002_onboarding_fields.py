"""add onboarding profile fields to users

Adds goal, learning_track, focus_areas, target_timeline_weeks, onboarding_completed
to the users table to drive goal-aware roadmaps + dashboard tailoring.

Revision ID: 0002_onboarding_fields
Revises: 0001_baseline
Create Date: 2026-06-20
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_onboarding_fields"
down_revision = "0001_baseline"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("goal", sa.String(length=40), nullable=True))
    op.add_column("users", sa.Column("learning_track", sa.String(length=100), nullable=True))
    op.add_column("users", sa.Column("focus_areas", sa.String(length=512), nullable=True, server_default=""))
    op.add_column("users", sa.Column("target_timeline_weeks", sa.Integer(), nullable=True))
    op.add_column(
        "users",
        sa.Column("onboarding_completed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )


def downgrade() -> None:
    op.drop_column("users", "onboarding_completed")
    op.drop_column("users", "target_timeline_weeks")
    op.drop_column("users", "focus_areas")
    op.drop_column("users", "learning_track")
    op.drop_column("users", "goal")
