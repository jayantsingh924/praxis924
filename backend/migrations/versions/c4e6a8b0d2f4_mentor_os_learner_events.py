"""mentor os phase B backbone — learner_events (Observe log)

Revision ID: c4e6a8b0d2f4
Revises: b3d5f7a9c1e2
Create Date: 2026-07-24

Mentor OS Phase B / ADR 0020. The append-only Observe log. New table, create_all-additive;
has_table-guarded for the CD create_all/migration race (CLAUDE.md). Empty until Mentor OS
emits events (which only fire once content is skill-tagged, post-beta).
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB


# revision identifiers, used by Alembic.
revision = "c4e6a8b0d2f4"
down_revision = "b3d5f7a9c1e2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if not insp.has_table("learner_events"):
        op.create_table(
            "learner_events",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("skill_id", UUID(as_uuid=True), nullable=True),
            sa.Column("lesson_id", UUID(as_uuid=True), nullable=True),
            sa.Column("event_type", sa.String(length=40), nullable=False),
            sa.Column("mode", sa.String(length=10), nullable=False, server_default="push"),
            sa.Column("payload", JSONB(), nullable=True),
            sa.Column("engine_version", sa.String(length=40), nullable=True),
            sa.Column("occurred_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        )
        op.create_index("ix_learner_events_user_id", "learner_events", ["user_id"])
        op.create_index("ix_learner_events_skill_id", "learner_events", ["skill_id"])
        op.create_index("ix_learner_events_event_type", "learner_events", ["event_type"])
        op.create_index("ix_learner_events_occurred_at", "learner_events", ["occurred_at"])


def downgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if insp.has_table("learner_events"):
        op.drop_table("learner_events")
