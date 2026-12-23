"""skill node aliases, status and level

Three ALTERs on `skill_nodes` for the canonical skill taxonomy (OpenSpec
fix-first-learner-onboarding, tasks 1.6/1.7):

- `aliases` — JSON list of the other words a JD uses for the skill; the requirement
  matcher treats each like the name.
- `status` — `active` (has lessons) | `planned` (mappable, no lessons yet). Existing rows
  become `active`.
- `level` — foundation | intermediate | professional; fresher ordering hint.

Revision ID: c3e8f1a2b4d6
Revises: b7c9d2e4f6a1
Create Date: 2026-12-20 00:00:00
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "c3e8f1a2b4d6"
down_revision = "b7c9d2e4f6a1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "skill_nodes",
        sa.Column("aliases", sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
                  nullable=True),
    )
    op.add_column(
        "skill_nodes",
        sa.Column("status", sa.String(length=20), server_default="active", nullable=False),
    )
    op.add_column("skill_nodes", sa.Column("level", sa.String(length=20), nullable=True))


def downgrade() -> None:
    op.drop_column("skill_nodes", "level")
    op.drop_column("skill_nodes", "status")
    op.drop_column("skill_nodes", "aliases")
