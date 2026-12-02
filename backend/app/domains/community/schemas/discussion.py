# Praxis924 — lesson discussion thread schemas (comments, replies, reports).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from uuid import UUID
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class CommentCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=4000)
    parent_id: Optional[UUID] = None


class CommentAuthorOut(BaseModel):
    id: UUID
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None

    class Config:
        from_attributes = True


class CommentOut(BaseModel):
    id: UUID
    content_id: UUID
    parent_id: Optional[UUID] = None
    content: str
    created_at: datetime
    author: CommentAuthorOut
    replies: List["CommentOut"] = []

    class Config:
        from_attributes = True


CommentOut.model_rebuild()


class ReportCreate(BaseModel):
    reason: str = Field(..., min_length=1, max_length=255)


class ReportedCommentOut(BaseModel):
    """A comment with at least one open report — the admin moderation queue view."""
    id: UUID
    content_id: UUID
    content: str
    is_hidden: bool
    created_at: datetime
    author: CommentAuthorOut
    report_count: int
    reasons: List[str]

    class Config:
        from_attributes = True
