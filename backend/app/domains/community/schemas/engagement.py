# Praxis924 — lesson engagement schemas (notes, likes/bookmarks, content issue reports).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from uuid import UUID
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

from app.domains.community.models.engagement import IssueReportReason, IssueReportStatus


# ----------------------------- Notes -----------------------------
class NoteCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=10000)
    section_id: Optional[UUID] = None


class NoteUpdate(BaseModel):
    content: str = Field(..., min_length=1, max_length=10000)


class NoteOut(BaseModel):
    id: UUID
    content_id: UUID
    section_id: Optional[UUID] = None
    content: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class NoteWithLessonOut(NoteOut):
    """A note annotated with its lesson (and section, if anchored) for the
    cross-lesson "My Notes" listing."""
    lesson_title: str
    section_label: Optional[str] = None


# ------------------------- Likes / bookmarks -------------------------
class LikeStateOut(BaseModel):
    liked: bool
    like_count: int


class BookmarkStateOut(BaseModel):
    bookmarked: bool


class LessonEngagementStateOut(BaseModel):
    liked: bool
    bookmarked: bool
    like_count: int


# --------------------------- Issue reports ----------------------------
class IssueReportCreate(BaseModel):
    reason: IssueReportReason
    note: Optional[str] = Field(default=None, max_length=4000)
    section_id: Optional[UUID] = None


class IssueReportOut(BaseModel):
    id: UUID
    content_id: UUID
    section_id: Optional[UUID] = None
    reason: IssueReportReason
    note: Optional[str] = None
    status: IssueReportStatus
    created_at: datetime

    class Config:
        from_attributes = True


class IssueReportStatusUpdate(BaseModel):
    status: IssueReportStatus
