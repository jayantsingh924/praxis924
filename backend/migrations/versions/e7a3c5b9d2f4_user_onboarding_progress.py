"""users.onboarding_progress (fix-first-learner-onboarding D9, approved 2026-12-20).

Where the learner is in the onboarding screens: {welcome_seen, language_confirmed,
target_text_draft}. A refresh used to restart onboarding and lose a pasted JD.

Revision ID: e7a3c5b9d2f4
Revises: d5f2a9c7e1b3
Create Date: 2026-12-20
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "e7a3c5b9d2f4"
down_revision = "d5f2a9c7e1b3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column(
        "onboarding_progress", sa.JSON().with_variant(postgresql.JSONB(), "postgresql"), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "onboarding_progress")
