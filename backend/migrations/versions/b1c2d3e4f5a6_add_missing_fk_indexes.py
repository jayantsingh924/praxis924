# Praxis924 — add missing indexes on hot / frequently-joined foreign keys.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""add missing fk indexes

Adds B-tree indexes on foreign-key columns that are filtered/joined but were
never indexed: chat_sessions.user_id (list a user's chats), notifications.actor_id,
lesson_contributions.reviewer_id, content_items.created_by, and the two
lesson_citations traceability FKs. Index names use SQLAlchemy's default
ix_<table>_<column> so they match the models' index=True metadata exactly.

Revision ID: b1c2d3e4f5a6
Revises: 545db093ed12
Create Date: 2026-07-13
"""
from alembic import op

revision = "b1c2d3e4f5a6"
down_revision = "545db093ed12"
branch_labels = None
depends_on = None

# (index name, table, column) — names are SQLAlchemy defaults for index=True.
_INDEXES = [
    ("ix_chat_sessions_user_id", "chat_sessions", "user_id"),
    ("ix_notifications_actor_id", "notifications", "actor_id"),
    ("ix_lesson_contributions_reviewer_id", "lesson_contributions", "reviewer_id"),
    ("ix_content_items_created_by", "content_items", "created_by"),
    ("ix_lesson_citations_chunk_id", "lesson_citations", "chunk_id"),
    ("ix_lesson_citations_data_source_id", "lesson_citations", "data_source_id"),
]


def upgrade() -> None:
    for name, table, column in _INDEXES:
        op.create_index(name, table, [column], unique=False)


def downgrade() -> None:
    for name, table, column in reversed(_INDEXES):
        op.drop_index(name, table_name=table)
