"""lesson_revisions.is_draft — draft-first AI generation

A draft is proposed content that has never been live. Generation writes into one
whenever the lesson is published, so learners keep reading the approved version until
an author publishes the draft: "AI can never overwrite published work. AI only
proposes changes. Authors publish them."

Guarded like its parent migration — create_all may have added the column already
because CD starts the backend before migrating.

Revision ID: d3f5a81c62e7
Revises: b7e4c2a9d150
Create Date: 2026-08-06
"""
from alembic import op
import sqlalchemy as sa

revision = "d3f5a81c62e7"
down_revision = "b7e4c2a9d150"
branch_labels = None
depends_on = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    if not insp.has_table("lesson_revisions"):
        return
    if any(c["name"] == "is_draft" for c in insp.get_columns("lesson_revisions")):
        return
    op.add_column(
        "lesson_revisions",
        sa.Column("is_draft", sa.Boolean(), nullable=False, server_default="false"),
    )
    op.create_index("ix_lesson_revisions_is_draft", "lesson_revisions", ["is_draft"])


def downgrade() -> None:
    op.drop_index("ix_lesson_revisions_is_draft", table_name="lesson_revisions")
    op.drop_column("lesson_revisions", "is_draft")
