"""exercise_attempts.source: distinguish diagnostic answers from practice (ADR 0032)

Revision ID: e5f7a9c2b4d8
Revises: d4e6f8b1c3a7
Create Date: 2026-08-21

Column-level guard, same reason as the goal_targets migration: `create_all` also produces this
column on a fresh database, and CD starts the app before running migrations.

`server_default="practice"` matches the model's own default so both build paths yield the same
schema — and so every pre-existing row keeps exactly the meaning it already had.
"""
import sqlalchemy as sa
from alembic import op

revision = "e5f7a9c2b4d8"
down_revision = "d4e6f8b1c3a7"
branch_labels = None
depends_on = None

TABLE = "exercise_attempts"


def _columns(bind) -> set:
    inspector = sa.inspect(bind)
    if not inspector.has_table(TABLE):
        return set()
    return {c["name"] for c in inspector.get_columns(TABLE)}


def upgrade() -> None:
    existing = _columns(op.get_bind())
    if existing and "source" not in existing:
        op.add_column(TABLE, sa.Column("source", sa.String(length=16), nullable=False,
                                       server_default="practice"))


def downgrade() -> None:
    if "source" in _columns(op.get_bind()):
        op.drop_column(TABLE, "source")
