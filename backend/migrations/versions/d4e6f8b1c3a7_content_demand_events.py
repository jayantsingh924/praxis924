"""content_demand_events: learner demand for skills with no published content

Revision ID: d4e6f8b1c3a7
Revises: c3d5f7a9b2e4
Create Date: 2026-08-20

Guarded like the goal_targets migration: `Base.metadata.create_all` also creates this table on
a fresh database (it runs before migrations in CD), so an unconditional create_table would fail
the deploy *after* the new code is live. Inspect first, create only if absent.
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "d4e6f8b1c3a7"
down_revision = "c3d5f7a9b2e4"
branch_labels = None
depends_on = None

TABLE = "content_demand_events"


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if inspector.has_table(TABLE):
        return
    op.create_table(
        TABLE,
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("goal_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("goal_targets.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("skill_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("skill_nodes.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("user_id", "goal_id", "skill_id",
                            name="uq_content_demand_learner_goal_skill"),
    )


def downgrade() -> None:
    if sa.inspect(op.get_bind()).has_table(TABLE):
        op.drop_table(TABLE)
