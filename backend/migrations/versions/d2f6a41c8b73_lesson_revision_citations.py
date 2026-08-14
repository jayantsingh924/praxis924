"""lesson_revisions.citations — citations follow the draft-first rule (G7)

Additive ALTER on an existing table, so `Base.metadata.create_all` CANNOT produce it (create_all
only creates missing tables, never new columns on existing ones) — this migration is the only path.

⚠️ The columns are NULLABLE and that is load-bearing, not laziness. `citations = NULL` means "this
revision recorded no citations" — true of every row written before this column existed — and a
restore must then LEAVE LIVE CITATIONS ALONE. `citations = []` means "explicitly none" and a restore
clears them. A NOT NULL default of `[]` would backfill every historical snapshot with "explicitly
none", so restoring any pre-G7 revision would silently wipe that lesson's sources.

Idempotent by inspection: re-running on a database that already has the columns is a clean no-op,
so a partially-applied deploy can be finished by re-running rather than by hand-stamping.

Revision ID: d2f6a41c8b73
Revises: b5d1e8f30a26
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "d2f6a41c8b73"
down_revision = "b5d1e8f30a26"
branch_labels = None
depends_on = None

TABLE = "lesson_revisions"


def _columns() -> set:
    return {c["name"] for c in sa.inspect(op.get_bind()).get_columns(TABLE)}


def upgrade() -> None:
    existing = _columns()
    if "citations" not in existing:
        op.add_column(
            TABLE,
            sa.Column("citations", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        )
    if "citation_count" not in existing:
        op.add_column(TABLE, sa.Column("citation_count", sa.Integer(), nullable=True))


def downgrade() -> None:
    existing = _columns()
    if "citation_count" in existing:
        op.drop_column(TABLE, "citation_count")
    if "citations" in existing:
        op.drop_column(TABLE, "citations")
