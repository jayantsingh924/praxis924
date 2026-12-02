# Praxis924 — link attempts to the content they were answered against (Stage 3, Commit 4).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""add exercise_attempts.exercise_revision_id

Additive: one nullable column and its FK. No backfill, deliberately and
permanently.

Backfilling would mean pointing every pre-Stage-3 attempt at a revision built
from TODAY's content — asserting that what the exercise says now is what the
learner answered then. For any exercise regenerated since the attempt, that
assertion is false, and there is no way to tell from the data which ones those
are. A NULL renders as "question no longer available" (task 3.8), which is
true. Do not add a backfill to this revision later.

ON DELETE SET NULL, matching `exercise_id`: an attempt is a historical record
and must outlive everything it references.

Revision ID: c9f6a3b5d8e2
Revises: b8e5f2a4c6d7
Create Date: 2026-07-18
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = "c9f6a3b5d8e2"
down_revision = "b8e5f2a4c6d7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "exercise_attempts",
        sa.Column("exercise_revision_id", UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_attempt_exercise_revision",
        "exercise_attempts", "exercise_revisions",
        ["exercise_revision_id"], ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_exercise_attempts_exercise_revision_id",
        "exercise_attempts", ["exercise_revision_id"],
    )


def downgrade() -> None:
    # Dropping this column discards the only link between an attempt and the
    # question it was answered against. The revisions themselves survive, but
    # nothing points at them — the association is not recoverable. Export
    # (attempt_id, exercise_revision_id) pairs first; see "Deploying a migration
    # that touches learner data" in docs/ops/production-deployment.md.
    op.drop_index("ix_exercise_attempts_exercise_revision_id", table_name="exercise_attempts")
    op.drop_constraint("fk_attempt_exercise_revision", "exercise_attempts", type_="foreignkey")
    op.drop_column("exercise_attempts", "exercise_revision_id")
