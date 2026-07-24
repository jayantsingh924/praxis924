"""mentor os phase 1 — learner_skill_state + exercise_attempts instrumentation

Revision ID: a2c4e6f8b1d3
Revises: f4b8a2c1d3e5
Create Date: 2026-07-24

Mentor OS Phase 1 / ADR 0019. `learner_skill_state` is a new table (create_all-additive) —
has_table-guarded for the CD create_all/migration race (CLAUDE.md). `exercise_attempts` gains
`hint_count` + `duration_ms` (nullable, unused until the Phase-3 client wiring) so the
memorize-vs-understood instrumentation needs no later schema change — the ALTER is the
load-bearing part (create_all never adds columns to an existing table).
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


# revision identifiers, used by Alembic.
revision = "a2c4e6f8b1d3"
down_revision = "f4b8a2c1d3e5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)

    if not insp.has_table("learner_skill_state"):
        op.create_table(
            "learner_skill_state",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("skill_id", UUID(as_uuid=True), sa.ForeignKey("skill_nodes.id", ondelete="CASCADE"), nullable=False),
            sa.Column("p_known", sa.Float(), nullable=False, server_default="0.25"),
            sa.Column("half_life_days", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("last_practiced_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("first_try_correct", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("distinct_items", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("engine_version", sa.String(length=40), nullable=False),
            sa.Column("rule_version", sa.String(length=40), nullable=False),
            sa.Column("evidence_hash", sa.String(length=64), nullable=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
            sa.UniqueConstraint("user_id", "skill_id", name="uq_learner_skill"),
        )
        op.create_index("ix_learner_skill_state_user_id", "learner_skill_state", ["user_id"])
        op.create_index("ix_learner_skill_state_skill_id", "learner_skill_state", ["skill_id"])

    ea_cols = {c["name"] for c in insp.get_columns("exercise_attempts")}
    if "hint_count" not in ea_cols:
        op.add_column("exercise_attempts", sa.Column("hint_count", sa.Integer(), nullable=True))
    if "duration_ms" not in ea_cols:
        op.add_column("exercise_attempts", sa.Column("duration_ms", sa.Integer(), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)

    ea_cols = {c["name"] for c in insp.get_columns("exercise_attempts")}
    if "duration_ms" in ea_cols:
        op.drop_column("exercise_attempts", "duration_ms")
    if "hint_count" in ea_cols:
        op.drop_column("exercise_attempts", "hint_count")

    if insp.has_table("learner_skill_state"):
        op.drop_table("learner_skill_state")
