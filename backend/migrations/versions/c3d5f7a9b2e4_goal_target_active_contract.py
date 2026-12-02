"""goal_targets: goal_type + status (one active goal per learner)

Revision ID: c3d5f7a9b2e4
Revises: b2c4e6a8d1f3
Create Date: 2026-08-20

`goal_targets` is created by `Base.metadata.create_all` (it has no CreateTable migration), so
on a FRESH database the table already arrives with these columns and this migration must be a
no-op. On an existing dev/prod database the table predates them and they have to be added —
hence the per-column inspection rather than an unconditional ALTER. CD starts the app before
running migrations, so create_all always wins that race; an unguarded ALTER here would fail
the deploy *after* the new code is live.

Both columns carry a server_default matching the model's, so the create_all path and the
migration path produce the same schema instead of silently differing.
"""
import sqlalchemy as sa
from alembic import op

revision = "c3d5f7a9b2e4"
down_revision = "b2c4e6a8d1f3"
branch_labels = None
depends_on = None

TABLE = "goal_targets"


def _columns(bind) -> set:
    inspector = sa.inspect(bind)
    if not inspector.has_table(TABLE):
        return set()          # create_all has not run yet either; nothing to alter
    return {c["name"] for c in inspector.get_columns(TABLE)}


def upgrade() -> None:
    bind = op.get_bind()
    existing = _columns(bind)
    if not existing:
        return
    if "goal_type" not in existing:
        op.add_column(TABLE, sa.Column("goal_type", sa.String(length=40), nullable=True))
    if "status" not in existing:
        op.add_column(
            TABLE,
            sa.Column("status", sa.String(length=16), nullable=False, server_default="active"),
        )
        op.create_index(op.f("ix_goal_targets_status"), TABLE, ["status"])


def downgrade() -> None:
    bind = op.get_bind()
    existing = _columns(bind)
    if "status" in existing:
        op.drop_index(op.f("ix_goal_targets_status"), table_name=TABLE)
        op.drop_column(TABLE, "status")
    if "goal_type" in existing:
        op.drop_column(TABLE, "goal_type")
