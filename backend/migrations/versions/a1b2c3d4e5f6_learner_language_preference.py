"""learner language preference + lesson/exercise translation tables

Revision ID: a1b2c3d4e5f6
Revises: e5f7a9c2b4d8
Create Date: 2026-08-21

Adds `users.preferred_language` (presentation-only learner preference, never
read by Mentor OS / mastery / planner) plus two ADDITIVE translation tables
(`lesson_section_translations`, `exercise_translations`) that carry Hindi
variants of learner-facing text without touching the identity of the English
rows they translate.

Column-level guard on `preferred_language`, same reason as the exercise_attempts
migration above it: `create_all` also produces this column on a fresh database,
and CD starts the app before running migrations, so this must be a no-op if the
column already exists. The two new TABLES are guarded with has_table() for the
same race — create_all may have already created them.
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "a1b2c3d4e5f6"
down_revision = "e5f7a9c2b4d8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    existing_user_cols = {c["name"] for c in inspector.get_columns("users")}
    if "preferred_language" not in existing_user_cols:
        op.add_column(
            "users",
            sa.Column("preferred_language", sa.String(length=5), nullable=False, server_default="en"),
        )

    if not inspector.has_table("lesson_section_translations"):
        op.create_table(
            "lesson_section_translations",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("section_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("lesson_sections.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("language", sa.String(length=5), nullable=False),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("status", sa.String(length=16), nullable=False, server_default="draft"),
            sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("source_version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
            sa.UniqueConstraint("section_id", "language", name="uq_section_translation_lang"),
        )
        op.create_index(
            "ix_lesson_section_translations_section_id",
            "lesson_section_translations", ["section_id"],
        )

    if not inspector.has_table("exercise_translations"):
        op.create_table(
            "exercise_translations",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("exercise_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("exercises.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("language", sa.String(length=5), nullable=False),
            sa.Column("question", sa.Text(), nullable=False),
            sa.Column("options", sa.Text(), nullable=True),
            sa.Column("solution", sa.Text(), nullable=True),
            sa.Column("status", sa.String(length=16), nullable=False, server_default="draft"),
            sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("source_version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
            sa.UniqueConstraint("exercise_id", "language", name="uq_exercise_translation_lang"),
        )
        op.create_index(
            "ix_exercise_translations_exercise_id",
            "exercise_translations", ["exercise_id"],
        )

    # `source_version` was added to the models AFTER this migration first ran in
    # dev (staleness tracking, Phase 2) — exactly the hybrid create_all/Alembic
    # race CLAUDE.md warns about: a table created by the `if not has_table()`
    # branch above, on an environment that applied this migration before that
    # column existed on the model, would otherwise never get it. Column-level
    # guard, same pattern as `preferred_language` above.
    for table in ("lesson_section_translations", "exercise_translations"):
        cols = {c["name"] for c in inspector.get_columns(table)}
        if "source_version" not in cols:
            op.add_column(table, sa.Column("source_version", sa.Integer(), nullable=False, server_default="1"))


def downgrade() -> None:
    op.drop_table("exercise_translations")
    op.drop_table("lesson_section_translations")
    op.drop_column("users", "preferred_language")
