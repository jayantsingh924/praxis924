# Praxis924 — Journey identity lines on learning paths (ADR 0031 / Journey plan §2-A).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""frameworks.identity + identity_future — owner-authored curriculum assets.

Who the learner IS once the path is theirs ("You build HTTP APIs") and who they WILL
be while it's ahead ("You'll protect your APIs"). Nullable, no defaults: NULL renders
as silence on the Journey (Article V), and nullable-without-default keeps the
create_all schema identical to the migrated one (CLAUDE.md hybrid rule).

Revision ID: a9e4c7b1f2d8
Revises: d3f5a81c62e7
"""
import sqlalchemy as sa
from alembic import op

revision = "a9e4c7b1f2d8"
down_revision = "d3f5a81c62e7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("frameworks", sa.Column("identity", sa.String(160), nullable=True))
    op.add_column("frameworks", sa.Column("identity_future", sa.String(160), nullable=True))


def downgrade() -> None:
    op.drop_column("frameworks", "identity_future")
    op.drop_column("frameworks", "identity")
