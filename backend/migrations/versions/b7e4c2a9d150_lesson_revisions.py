"""lesson_revisions — version history for authored lesson content

Every AI action (regenerate, fill-gaps, revise, CCSS pull) snapshots a lesson into this
table BEFORE overwriting it, so an accidental click can always be undone. This is the
section-side twin of `exercise_revisions`, which already protected exercises (ADR-0010).

⚠️ GUARDED CREATE. CD starts the backend before running migrations, so
`Base.metadata.create_all` may have already created this table by the time Alembic runs —
an unconditional `op.create_table` would then fail with DuplicateTable and break the whole
deploy AFTER the new code is live (this happened on 2026-07-19). The has_table check makes
the migration a no-op in that case while still creating the table on any DB that lacks it.

Revision ID: b7e4c2a9d150
Revises: c2d8a6f1e93b
Create Date: 2026-08-06
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "b7e4c2a9d150"
down_revision = "c2d8a6f1e93b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if sa.inspect(op.get_bind()).has_table("lesson_revisions"):
        return
    op.create_table(
        "lesson_revisions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "lesson_id", postgresql.UUID(as_uuid=True),
            sa.ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False, index=True,
        ),
        sa.Column("revision_number", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=40), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column(
            "actor_id", postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
        ),
        sa.Column("lesson_status", sa.String(length=20), nullable=True),
        sa.Column("generation_status", sa.String(length=20), nullable=True),
        # server_default alongside the model's Python default: create_all and this
        # migration must build the SAME schema, or the two paths silently diverge.
        sa.Column("sections", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("exercises", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("section_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("exercise_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("content_chars", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "created_at", sa.DateTime(timezone=True),
            server_default=sa.func.now(), nullable=True, index=True,
        ),
        sa.UniqueConstraint("lesson_id", "revision_number", name="uq_lesson_revision_number"),
    )


def downgrade() -> None:
    op.drop_table("lesson_revisions")
