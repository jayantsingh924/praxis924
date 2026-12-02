# Praxis924 — immutable exercise content snapshots (Stage 3, Commit 2).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""add exercise_revisions

Stage 3 of preserve-exercise-attempts-on-regeneration. Purely additive: a new
table, no backfill, no changes to any existing table. Safe to deploy and sit
idle — nothing writes to it until Commit 3 wires persistence.

No backfill is possible, and none is attempted. A revision records what an
exercise's content WAS at a point in time; for exercises that existed before
this table, that history was never captured and inventing a "revision 1" from
today's content would assert that current content is what past learners
answered against. Pre-existing attempts keep a NULL revision and render as
"question no longer available" (task 3.8) — an honest gap beats fabricated
provenance.

Revision ID: b8e5f2a4c6d7
Revises: a7d4e1f3c5b6
Create Date: 2026-07-18
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.dialects.postgresql import UUID

revision = "b8e5f2a4c6d7"
down_revision = "a7d4e1f3c5b6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # `create_all` at startup ALSO creates new tables (the hybrid model in
    # CLAUDE.md), and the backend boots before CD runs migrations — so on any
    # environment that has started the new code even once, this table already
    # exists and an unconditional create_table fails with DuplicateTable. That
    # is exactly how the 2026-07-19 deploy failed. Skip rather than fight it:
    # both paths build the table from the same model, and the equivalence was
    # verified by diffing a production table against a migration-built one.
    if sa.inspect(op.get_bind()).has_table("exercise_revisions"):
        return

    op.create_table(
        "exercise_revisions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        # SET NULL, not CASCADE: the revision must outlive its exercise, or an
        # attempt's snapshot dies with the exercise — the exact loss Stages 1-2
        # exist to prevent.
        sa.Column(
            "exercise_id", UUID(as_uuid=True),
            sa.ForeignKey("exercises.id", ondelete="SET NULL"), nullable=True,
        ),
        # CASCADE with the lesson: a revision is generated content and goes when
        # the lesson does (e.g. the one-time v2 baseline reset).
        sa.Column(
            "lesson_id", UUID(as_uuid=True),
            sa.ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False,
        ),
        sa.Column("slot_key", sa.String(length=50), nullable=True),
        # MUST be postgresql.ENUM with create_type=False, not sa.Enum: `create_type`
        # is not a parameter of sa.Enum, so it is silently ignored and SQLAlchemy
        # emits `CREATE TYPE exercisetype ...`, which fails with DuplicateObject
        # because `exercises.exercise_type` already created that type. Caught by
        # applying this migration to a scratch database rather than trusting it.
        sa.Column(
            "exercise_type",
            postgresql.ENUM("mcq", "fill_blank", "calculation", name="exercisetype", create_type=False),
            nullable=False,
        ),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("options", sa.Text(), nullable=True),
        sa.Column("answer", sa.Text(), nullable=True),
        sa.Column("solution", sa.Text(), nullable=True),
        sa.Column("objective", sa.Text(), nullable=True),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("hash_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("exercise_id", "content_hash", name="uq_revision_exercise_content"),
    )
    op.create_index("ix_exercise_revisions_exercise_id", "exercise_revisions", ["exercise_id"])
    op.create_index("ix_exercise_revisions_lesson_id", "exercise_revisions", ["lesson_id"])
    op.create_index("ix_exercise_revisions_content_hash", "exercise_revisions", ["content_hash"])


def downgrade() -> None:
    # Dropping this table destroys every content snapshot. Attempts written
    # after Commit 4 carry exercise_revision_id; those references are the only
    # record of what a learner actually answered. Export before downgrading —
    # see "Deploying a migration that touches learner data" in
    # docs/ops/production-deployment.md.
    op.drop_index("ix_exercise_revisions_content_hash", table_name="exercise_revisions")
    op.drop_index("ix_exercise_revisions_lesson_id", table_name="exercise_revisions")
    op.drop_index("ix_exercise_revisions_exercise_id", table_name="exercise_revisions")
    op.drop_table("exercise_revisions")
