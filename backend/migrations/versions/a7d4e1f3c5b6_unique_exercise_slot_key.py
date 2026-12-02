# Praxis924 — enforce slot-key uniqueness (Stage 2, Commit 3b).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""unique (lesson_id, slot_key) on exercises

Runs only after the backfill revision verified zero NULLs and zero duplicates.
Postgres UNIQUE ignores NULL rows, so admin-authored exercises (slot_key NULL,
outside the generation plan) can coexist freely.

Revision ID: a7d4e1f3c5b6
Revises: f6c3d0e2b4a5
Create Date: 2026-07-18
"""
from alembic import op

revision = "a7d4e1f3c5b6"
down_revision = "f6c3d0e2b4a5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_unique_constraint("uq_exercise_lesson_slot", "exercises", ["lesson_id", "slot_key"])


def downgrade() -> None:
    op.drop_constraint("uq_exercise_lesson_slot", "exercises", type_="unique")
