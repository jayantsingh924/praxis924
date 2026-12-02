# Praxis924 — add subscription_payments (revenue/transaction history).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# NOTE: this table is ALSO created by Base.metadata.create_all at startup (the model
# is imported in main.py). CD starts the backend before running migrations, so
# create_all usually wins the race and creates the table first — this migration is
# therefore GUARDED (returns early if the table already exists) so the deploy can't
# die with DuplicateTable. It exists so the CI migration-drift check has a matching
# revision and a migration-only rebuild still gets the table.

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "a1c2e3f4d5b6"
down_revision = "f3a7c1d9e4b2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if sa.inspect(op.get_bind()).has_table("subscription_payments"):
        return
    op.create_table(
        "subscription_payments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("razorpay_payment_id", sa.String(), nullable=False),
        sa.Column("razorpay_subscription_id", sa.String(), nullable=True),
        sa.Column("plan", sa.String(), nullable=True),
        sa.Column("amount", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("currency", sa.String(), nullable=False, server_default="INR"),
        sa.Column("status", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    # Index shapes mirror the model column flags exactly (index=/unique=), so the CI
    # migration-drift check sees no diff between models and a migration-built schema.
    op.create_index("ix_subscription_payments_user_id", "subscription_payments", ["user_id"])
    op.create_index(
        "ix_subscription_payments_razorpay_payment_id", "subscription_payments",
        ["razorpay_payment_id"], unique=True,
    )
    op.create_index(
        "ix_subscription_payments_razorpay_subscription_id", "subscription_payments",
        ["razorpay_subscription_id"],
    )


def downgrade() -> None:
    op.drop_table("subscription_payments")
