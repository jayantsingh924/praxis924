"""mentor os phase 2 — learner_daily_plan (planner cache)

Revision ID: b3d5f7a9c1e2
Revises: a2c4e6f8b1d3
Create Date: 2026-07-24

Mentor OS Phase 2 / Spec 5. New table, create_all-additive; has_table-guarded for the CD
create_all/migration race (CLAUDE.md). Empty until the planner produces plans (post-beta,
once content is skill-tagged).
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB


# revision identifiers, used by Alembic.
revision = "b3d5f7a9c1e2"
down_revision = "a2c4e6f8b1d3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if not insp.has_table("learner_daily_plan"):
        op.create_table(
            "learner_daily_plan",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("plan_date", sa.Date(), nullable=False),
            sa.Column("items", JSONB(), nullable=False),
            sa.Column("est_minutes", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("engine_version", sa.String(length=40), nullable=False),
            sa.Column("rule_version", sa.String(length=40), nullable=False),
            sa.Column("generated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
            sa.UniqueConstraint("user_id", "plan_date", name="uq_learner_daily_plan"),
        )
        op.create_index("ix_learner_daily_plan_user_id", "learner_daily_plan", ["user_id"])


def downgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if insp.has_table("learner_daily_plan"):
        op.drop_table("learner_daily_plan")
