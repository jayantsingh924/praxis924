# Praxis924 — Completion State Machine explicit-act columns (contract 2026-07-31).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""lesson_progress: reading_finished_at + quiz_reviewed_at (explicit learner acts)

The canonical lesson_state is DERIVED (contract D2), so this migration adds only
the two facts that cannot be derived from existing evidence: the learner saying
"I finished reading" (D4) and "I reviewed my wrong answers" (Amendment 1 / OQ-1).
Pure ALTER on an existing table — exactly the case Alembic owns under the hybrid
rule; create_all never adds columns. Nullable, no server_default needed: NULL is
the real "act not taken" state for every existing row.

Revision ID: e8a1b4c7d2f9
Revises: fa7bd293c9c0
Create Date: 2026-07-31
"""
import sqlalchemy as sa
from alembic import op

revision = "e8a1b4c7d2f9"
down_revision = "fa7bd293c9c0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("lesson_progress", sa.Column("reading_finished_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("lesson_progress", sa.Column("quiz_reviewed_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("lesson_progress", "quiz_reviewed_at")
    op.drop_column("lesson_progress", "reading_finished_at")
