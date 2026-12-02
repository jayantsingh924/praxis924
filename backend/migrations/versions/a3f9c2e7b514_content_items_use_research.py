"""content_items.use_research — per-lesson research opt-out

Phase 1 of research-grounding-admin-ui. Purely ADDITIVE and safe to deploy alone:
nothing reads the column until the generation guard ships, and an unread NULL column
changes no behaviour.

⚠️ NULLABLE WITH NO SERVER_DEFAULT, AND THAT IS THE POINT.

The column is tri-state and the third state carries the compatibility guarantee:

    NULL  -> never specified; resolve a usable research pack (behaviour that existed
             before this column, which every lesson on the platform relies on)
    True  -> admin chose research-backed
    False -> admin chose standard; skip pack resolution

A `server_default` here would rewrite every existing row into a choice no admin ever
made. On the 24 of 25 Learning Paths with no research pack that is invisible; on the
one with a pack it silently turns research off for content already generated with it.
So this column deliberately does NOT follow the usual "declare a server_default so
create_all and Alembic agree" rule — for a nullable column with no default, the two
paths already produce identical schemas (the same reasoning `Framework.identity`
documents in models/content.py).

GUARDED, per this directory's convention. CD starts the backend BEFORE running
migrations, so `Base.metadata.create_all` wins the race. `content_items` is an
EXISTING table and create_all does not add columns to existing tables — so the ALTER
genuinely must run — but it is still guarded so a re-run, or a database where
create_all somehow got there first, converges instead of dying with DuplicateColumn
and failing the deploy after the new code is already live.

Revision ID: a3f9c2e7b514
Revises: c7a3e15b9d24
Create Date: 2026-08-12
"""
from alembic import op
import sqlalchemy as sa

revision = "a3f9c2e7b514"
down_revision = "c7a3e15b9d24"
branch_labels = None
depends_on = None


def _has_column(insp, table: str, column: str) -> bool:
    if not insp.has_table(table):
        return False
    return any(c["name"] == column for c in insp.get_columns(table))


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    if not insp.has_table("content_items"):
        return
    if _has_column(insp, "content_items", "use_research"):
        return
    op.add_column(
        "content_items",
        sa.Column("use_research", sa.Boolean(), nullable=True),
    )


def downgrade() -> None:
    insp = sa.inspect(op.get_bind())
    if _has_column(insp, "content_items", "use_research"):
        op.drop_column("content_items", "use_research")
