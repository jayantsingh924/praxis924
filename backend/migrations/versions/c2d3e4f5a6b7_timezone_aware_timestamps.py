# Praxis924 — make all timestamp columns timezone-aware with DB-side defaults.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""timezone aware timestamps

Converts every DateTime column to timestamptz (interpreting existing naive
values as UTC — lossless, since the app wrote naive UTC via datetime.utcnow),
and adds a DB-side `server_default now()` to the columns that previously relied
only on a Python-side default. Columns with no prior default (nullable event
timestamps like deleted_at/started_at/read_at) get the type change only.

Revision ID: c2d3e4f5a6b7
Revises: b1c2d3e4f5a6
Create Date: 2026-07-13
"""
import sqlalchemy as sa
from alembic import op

revision = "c2d3e4f5a6b7"
down_revision = "b1c2d3e4f5a6"
branch_labels = None
depends_on = None

# (table, column, had_python_default) — had_python_default True => also gets a
# DB server_default now(); False => type change only (nullable event columns).
_COLUMNS = [
    ("users", "created_at", True), ("users", "updated_at", True),
    ("chat_sessions", "created_at", True),
    ("chat_messages", "created_at", True),
    ("chat_audit_log", "created_at", True),
    ("technologies", "created_at", True), ("technologies", "updated_at", True), ("technologies", "deleted_at", False),
    ("frameworks", "created_at", True), ("frameworks", "updated_at", True), ("frameworks", "deleted_at", False),
    ("content_items", "created_at", True), ("content_items", "updated_at", True), ("content_items", "deleted_at", False),
    ("generation_runs", "created_at", True), ("generation_runs", "updated_at", True),
    ("generation_runs", "queued_at", True), ("generation_runs", "started_at", False), ("generation_runs", "finished_at", False),
    ("lesson_sections", "created_at", True), ("lesson_sections", "updated_at", True),
    ("exercises", "created_at", True),
    ("data_sources", "created_at", True), ("data_sources", "updated_at", True),
    ("content_chunks", "created_at", True),
    ("lesson_citations", "created_at", True),
    ("lesson_contributions", "created_at", True), ("lesson_contributions", "updated_at", True), ("lesson_contributions", "reviewed_at", False),
    ("lesson_challenges", "created_at", True), ("lesson_challenges", "updated_at", True),
    ("challenge_attempts", "created_at", True),
    ("lesson_notes", "created_at", True), ("lesson_notes", "updated_at", True),
    ("lesson_likes", "created_at", True),
    ("lesson_bookmarks", "created_at", True),
    ("discussion_comments", "created_at", True),
    ("discussion_reports", "created_at", True),
    ("content_issue_reports", "created_at", True), ("content_issue_reports", "updated_at", True),
    ("user_follows", "created_at", True),
    ("notifications", "created_at", True), ("notifications", "read_at", False),
    ("lesson_progress", "created_at", True), ("lesson_progress", "updated_at", True), ("lesson_progress", "completed_at", False),
    ("exercise_attempts", "created_at", True),
    ("review_schedules", "created_at", True), ("review_schedules", "updated_at", True), ("review_schedules", "last_reviewed_at", False),
    ("user_achievements", "unlocked_at", True),
    ("user_sessions", "login_at", True), ("user_sessions", "last_seen_at", True), ("user_sessions", "ended_at", False),
    ("lesson_time_spent", "last_heartbeat_at", True),
]


def upgrade() -> None:
    for table, column, had_default in _COLUMNS:
        kwargs = {
            "type_": sa.DateTime(timezone=True),
            "postgresql_using": f"{column} AT TIME ZONE 'UTC'",
        }
        if had_default:
            kwargs["server_default"] = sa.text("now()")
        op.alter_column(table, column, **kwargs)


def downgrade() -> None:
    for table, column, had_default in _COLUMNS:
        kwargs = {
            "type_": sa.DateTime(timezone=False),
            "postgresql_using": f"{column} AT TIME ZONE 'UTC'",
        }
        if had_default:
            # Restore the pre-migration state: no DB-side default (it was a
            # Python-side default only).
            kwargs["server_default"] = None
        op.alter_column(table, column, **kwargs)
