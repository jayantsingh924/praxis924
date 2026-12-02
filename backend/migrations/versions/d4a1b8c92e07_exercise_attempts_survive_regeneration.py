# Praxis924 — decouple learner attempt history from exercise row lifetime.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""exercise_attempts survive exercise regeneration

Regenerating a lesson replaces its exercises wholesale: the generation workflow
DELETEs every Exercise row for the lesson and re-inserts with fresh UUIDs. With
`exercise_attempts.exercise_id` carrying ON DELETE CASCADE, that delete silently
destroyed every learner's attempt history for the lesson — reachable from the
unguarded bulk "Generate" action in the admin console.

This widens the column to nullable and swaps CASCADE for SET NULL, so a deleted
exercise orphans the attempt instead of deleting it. Attempt rows are historical
records of what a learner did; they must outlive the content they were answered
against.

The FK constraint name is looked up rather than hardcoded: the table was created
by `Base.metadata.create_all`, so the name is a Postgres default, and a wrong
guess here would fail mid-deploy on production.

Revision ID: d4a1b8c92e07
Revises: c8e5f2b3a7d1
Create Date: 2026-07-18
"""
from alembic import op
import sqlalchemy as sa

revision = "d4a1b8c92e07"
down_revision = "c8e5f2b3a7d1"
branch_labels = None
depends_on = None

_TABLE = "exercise_attempts"
_COLUMN = "exercise_id"
_REFERRED = "exercises"


def _fk_name(conn) -> str:
    """Resolve the actual FK constraint name on exercise_attempts.exercise_id."""
    row = conn.execute(
        sa.text(
            """
            SELECT tc.constraint_name
            FROM information_schema.table_constraints AS tc
            JOIN information_schema.key_column_usage AS kcu
              ON tc.constraint_name = kcu.constraint_name
             AND tc.table_schema = kcu.table_schema
            WHERE tc.constraint_type = 'FOREIGN KEY'
              AND tc.table_name = :table
              AND kcu.column_name = :column
            """
        ),
        {"table": _TABLE, "column": _COLUMN},
    ).first()
    if not row:
        raise RuntimeError(
            f"No foreign key found on {_TABLE}.{_COLUMN}; refusing to guess a "
            "constraint name during a migration that protects learner data."
        )
    return row[0]


def upgrade() -> None:
    conn = op.get_bind()
    name = _fk_name(conn)

    op.drop_constraint(name, _TABLE, type_="foreignkey")
    op.alter_column(_TABLE, _COLUMN, existing_type=sa.dialects.postgresql.UUID(), nullable=True)
    op.create_foreign_key(name, _TABLE, _REFERRED, [_COLUMN], ["id"], ondelete="SET NULL")


def downgrade() -> None:
    """DESTRUCTIVE. Restoring NOT NULL requires removing rows whose exercise is gone.

    Those orphans are exactly the learner history this migration exists to
    preserve, so the deletion is explicit here rather than left for a later
    CASCADE to do silently. Do not run this on production without first
    exporting `SELECT * FROM exercise_attempts WHERE exercise_id IS NULL`.
    """
    conn = op.get_bind()
    name = _fk_name(conn)

    conn.execute(sa.text(f"DELETE FROM {_TABLE} WHERE {_COLUMN} IS NULL"))

    op.drop_constraint(name, _TABLE, type_="foreignkey")
    op.alter_column(_TABLE, _COLUMN, existing_type=sa.dialects.postgresql.UUID(), nullable=False)
    op.create_foreign_key(name, _TABLE, _REFERRED, [_COLUMN], ["id"], ondelete="CASCADE")
