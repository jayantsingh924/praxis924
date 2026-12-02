"""platform_settings — DB-backed admin product switches (research on/off)

Additive: one new table, nothing altered. Deploys on its own and changes no observable
behaviour, because the seeded value is false and the resolver treats an absent row as false too.

⚠️ GUARDED CREATE, and the guard is load-bearing, not defensive padding.
CD starts the backend BEFORE running migrations, and `Base.metadata.create_all` runs in the
app's lifespan — so by the time this migration executes, `platform_settings` already exists.
An unconditional `op.create_table` would raise `DuplicateTable` and fail the whole deploy
*after* the new code was already live. That is exactly how the 2026-07-19 Stage 3 deploy broke.

Revision ID: b5d1e8f30a26
Revises: a3f9c2e7b514
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "b5d1e8f30a26"
down_revision = "a3f9c2e7b514"
branch_labels = None
depends_on = None

TABLE = "platform_settings"


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table(TABLE):
        op.create_table(
            TABLE,
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("key", sa.String(length=64), nullable=False),
            # server_default mirrors the model. Declaring it in only one of the two places is
            # how `create_all` and Alembic silently build different schemas from one model.
            sa.Column("bool_value", sa.Boolean(), nullable=False, server_default="false"),
            sa.Column("json_value", postgresql.JSONB(), nullable=True),
            sa.Column("updated_by", postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True),
                      server_default=sa.func.now(), nullable=True),
            sa.Column("updated_at", sa.DateTime(timezone=True),
                      server_default=sa.func.now(), nullable=True),
            sa.ForeignKeyConstraint(["updated_by"], ["users.id"], ondelete="SET NULL"),
            sa.UniqueConstraint("key", name="uq_platform_settings_key"),
        )
        op.create_index("ix_platform_settings_key", TABLE, ["key"], unique=True)

    # Seed the switch OFF. Idempotent, and the resolver treats a missing row as false anyway,
    # so this only makes the stored state explicit for an admin reading the table.
    op.execute(
        sa.text(
            "INSERT INTO platform_settings (id, key, bool_value) "
            "SELECT gen_random_uuid(), 'research_enabled', false "
            "WHERE NOT EXISTS (SELECT 1 FROM platform_settings WHERE key = 'research_enabled')"
        )
    )


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if inspector.has_table(TABLE):
        op.drop_index("ix_platform_settings_key", table_name=TABLE)
        op.drop_table(TABLE)
