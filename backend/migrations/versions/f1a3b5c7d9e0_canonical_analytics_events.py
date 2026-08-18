"""canonical analytics events — analytics_events (platform analytics log)

Revision ID: f1a3b5c7d9e0
Revises: d2f6a41c8b73
Create Date: 2026-08-15

`canonical-analytics-events` (OpenSpec change). A NEW, separately-named table from Mentor OS's
`learner_events` (see `c4e6a8b0d2f4_mentor_os_learner_events.py`) — do not merge them; see
models/analytics_event.py for the "why two logs" rationale. New table, create_all-additive;
has_table-guarded for the CD create_all/migration race (CLAUDE.md). Empty until emission is wired
up at the five canonical write points (session start/end, lesson completion, exercise attempt,
challenge submission).
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB


# revision identifiers, used by Alembic.
revision = "f1a3b5c7d9e0"
down_revision = "d2f6a41c8b73"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if not insp.has_table("analytics_events"):
        op.create_table(
            "analytics_events",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("event_type", sa.String(length=50), nullable=False),
            sa.Column("lesson_id", UUID(as_uuid=True), nullable=True),
            sa.Column("exercise_id", UUID(as_uuid=True), nullable=True),
            sa.Column("payload", JSONB(), nullable=True),
            sa.Column("occurred_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        )
        op.create_index("ix_analytics_events_user_id", "analytics_events", ["user_id"])
        op.create_index("ix_analytics_events_event_type", "analytics_events", ["event_type"])
        op.create_index("ix_analytics_events_occurred_at", "analytics_events", ["occurred_at"])

    # Checked independently of the has_table guard above: if create_all won the
    # startup race and created the bare table first (the CD race CLAUDE.md warns
    # about), the block above is skipped entirely and this composite index would
    # otherwise silently never get created — it isn't declared as a single-column
    # `index=True` the model could produce standalone. Model also declares this
    # index directly (see analytics_event.py's __table_args__) so create_all
    # produces it going forward too; this branch only needs to backfill it onto a
    # DB that already has the table without it.
    existing_indexes = {ix["name"] for ix in insp.get_indexes("analytics_events")} if insp.has_table("analytics_events") else set()
    if "ix_analytics_events_user_occurred" not in existing_indexes:
        op.create_index(
            "ix_analytics_events_user_occurred", "analytics_events", ["user_id", "occurred_at"],
        )


def downgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if insp.has_table("analytics_events"):
        op.drop_table("analytics_events")
