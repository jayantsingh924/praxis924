"""add profile fields to users

Adds phone, avatar_url, email_verified to the users table for the profile
section (contact number, profile photo, email verification).

Revision ID: 0003_profile_fields
Revises: 0002_onboarding_fields
Create Date: 2026-07-08
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_profile_fields"
down_revision = "0002_onboarding_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("phone", sa.String(length=20), nullable=True))
    op.add_column("users", sa.Column("avatar_url", sa.String(length=512), nullable=True))
    op.add_column(
        "users",
        sa.Column("email_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )


def downgrade() -> None:
    op.drop_column("users", "email_verified")
    op.drop_column("users", "avatar_url")
    op.drop_column("users", "phone")
