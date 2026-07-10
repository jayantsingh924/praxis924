# Praxis924 — lesson engagement: notes, likes/bookmarks, discussions, content issue reports.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

import uuid
import enum
from datetime import datetime

from sqlalchemy import Column, Boolean, DateTime, Enum, ForeignKey, Text, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class IssueReportReason(str, enum.Enum):
    incorrect = "incorrect"
    outdated = "outdated"
    unclear = "unclear"
    other = "other"


class IssueReportStatus(str, enum.Enum):
    open = "open"
    resolved = "resolved"
    dismissed = "dismissed"


class LessonNote(Base):
    """A learner's private note on a lesson, optionally anchored to one section."""
    __tablename__ = "lesson_notes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    content_id = Column(UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False, index=True)
    # ON DELETE SET NULL: if the section is removed/regenerated (e.g. by fill-gaps),
    # the note survives as a whole-lesson note rather than being lost.
    section_id = Column(UUID(as_uuid=True), ForeignKey("lesson_sections.id", ondelete="SET NULL"), nullable=True)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class LessonLike(Base):
    """One row per (learner, lesson) while the learner has the lesson liked."""
    __tablename__ = "lesson_likes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    content_id = Column(UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (UniqueConstraint("user_id", "content_id", name="uq_lesson_like_user_content"),)


class LessonBookmark(Base):
    """One row per (learner, lesson) while the learner has the lesson bookmarked/saved."""
    __tablename__ = "lesson_bookmarks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    content_id = Column(UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    __table_args__ = (UniqueConstraint("user_id", "content_id", name="uq_lesson_bookmark_user_content"),)


class DiscussionComment(Base):
    """A lesson discussion comment or reply. `parent_id` set = a single-level reply
    to a top-level comment (no arbitrary nesting). `is_hidden` is a soft-moderation
    flag set by an admin — the row is retained, just excluded from learner listings."""
    __tablename__ = "discussion_comments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    content_id = Column(UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False, index=True)
    parent_id = Column(UUID(as_uuid=True), ForeignKey("discussion_comments.id", ondelete="CASCADE"), nullable=True, index=True)
    content = Column(Text, nullable=False)
    is_hidden = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    author = relationship("User", foreign_keys=[user_id])


class DiscussionReport(Base):
    """A learner's report of a discussion comment (one per user per comment)."""
    __tablename__ = "discussion_reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    comment_id = Column(UUID(as_uuid=True), ForeignKey("discussion_comments.id", ondelete="CASCADE"), nullable=False, index=True)
    reason = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (UniqueConstraint("user_id", "comment_id", name="uq_discussion_report_user_comment"),)


class ContentIssueReport(Base):
    """A learner-flagged content issue on a lesson (optionally a specific section),
    reviewed by admins as a manual signal toward the existing fill-gaps flow."""
    __tablename__ = "content_issue_reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    content_id = Column(UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False, index=True)
    section_id = Column(UUID(as_uuid=True), ForeignKey("lesson_sections.id", ondelete="SET NULL"), nullable=True)
    reason = Column(Enum(IssueReportReason), nullable=False)
    note = Column(Text, nullable=True)
    status = Column(Enum(IssueReportStatus), nullable=False, default=IssueReportStatus.open, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
