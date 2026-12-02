# Praxis924 — additive columns for stable exercise identity (Stage 2, Commit 2).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""add exercises.slot_key and exercises.objective (additive only)

Stage 2 of preserve-exercise-attempts-on-regeneration. Deliberately contains
NO backfill and NO constraint — this revision must be safe to deploy and sit
idle (expand/contract). Backfill and the (lesson_id, slot_key) unique
constraint follow in separate revisions once the columns exist everywhere.

slot_key: business identity within the lesson's generation plan
("<type>.<variant>.<ordinal>", e.g. "mcq.std.03"). NULL = authored outside
the plan (admin-added), never targeted by regeneration.

objective: the learning objective the slot was planned against — computed by
the planner since it existed, discarded at persist time until now.

Revision ID: e5b2c9d1a3f4
Revises: d4a1b8c92e07
Create Date: 2026-07-18
"""
from alembic import op
import sqlalchemy as sa

revision = "e5b2c9d1a3f4"
down_revision = "d4a1b8c92e07"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("exercises", sa.Column("slot_key", sa.String(length=50), nullable=True))
    op.add_column("exercises", sa.Column("objective", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("exercises", "objective")
    op.drop_column("exercises", "slot_key")
