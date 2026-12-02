# Praxis924 — backfill slot keys for pre-Stage-2 exercises (Stage 2, Commit 3a).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""backfill exercises.slot_key from order_index within exercise type

Every existing exercise gets a positional key: ordinal within its
(lesson_id, exercise_type) group ordered by order_index (created_at, id as
tiebreakers), rendered as "<type>.std.<NN>". Legacy kinds (fill_blank,
calculation) are keyed too — they will never be regenerated (the planner is
mcq-only), but a keyed row is addressable and an unkeyed one is invisible to
any future migration.

The migration VERIFIES its own work and raises on any NULL or duplicate
(lesson_id, slot_key) — the unique constraint lands in the next revision, and
adding it on top of a bad backfill would fail mid-deploy instead of here,
where the error names the offending rows.

Revision ID: f6c3d0e2b4a5
Revises: e5b2c9d1a3f4
Create Date: 2026-07-18
"""
from alembic import op
import sqlalchemy as sa

revision = "f6c3d0e2b4a5"
down_revision = "e5b2c9d1a3f4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    conn.execute(sa.text(
        """
        WITH ranked AS (
            SELECT id,
                   exercise_type::text AS etype,
                   row_number() OVER (
                       PARTITION BY lesson_id, exercise_type
                       ORDER BY order_index, created_at, id
                   ) - 1 AS ord
            FROM exercises
            WHERE slot_key IS NULL
        )
        UPDATE exercises e
        SET slot_key = ranked.etype || '.std.' || lpad(ranked.ord::text, 2, '0')
        FROM ranked
        WHERE e.id = ranked.id
        """
    ))

    remaining_null = conn.execute(
        sa.text("SELECT count(*) FROM exercises WHERE slot_key IS NULL")
    ).scalar()
    if remaining_null:
        raise RuntimeError(
            f"Backfill left {remaining_null} exercises without a slot_key; aborting "
            "before the unique-constraint revision can fail on them."
        )

    dupes = conn.execute(sa.text(
        """
        SELECT lesson_id, slot_key, count(*)
        FROM exercises
        GROUP BY lesson_id, slot_key
        HAVING count(*) > 1
        LIMIT 5
        """
    )).fetchall()
    if dupes:
        raise RuntimeError(f"Backfill produced duplicate (lesson_id, slot_key) pairs: {dupes}")


def downgrade() -> None:
    # Only removes keys this migration could have written; admin-authored rows
    # created after Stage 2 keep their NULL either way.
    op.get_bind().execute(sa.text("UPDATE exercises SET slot_key = NULL"))
