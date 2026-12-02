# Praxis924 — lesson engagement data access (notes, likes/bookmarks, content issue reports).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from datetime import datetime, timezone
from uuid import UUID
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.domains.community.models.engagement import LessonNote, LessonLike, LessonBookmark, ContentIssueReport, IssueReportStatus
from app.domains.curriculum.models.content import ContentItem, ContentStatus, LessonSection


class EngagementRepository:
    # ── Notes ────────────────────────────────────────────────────────────────

    def create_note(self, db: Session, *, user_id: UUID, content_id: UUID,
                     section_id: Optional[UUID], content: str) -> LessonNote:
        note = LessonNote(user_id=user_id, content_id=content_id, section_id=section_id, content=content)
        db.add(note)
        db.commit()
        db.refresh(note)
        return note

    def get_note(self, db: Session, note_id: UUID) -> Optional[LessonNote]:
        return db.query(LessonNote).filter(LessonNote.id == note_id).first()

    def update_note(self, db: Session, note: LessonNote, content: str) -> LessonNote:
        note.content = content
        note.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(note)
        return note

    def delete_note(self, db: Session, note: LessonNote) -> None:
        db.delete(note)
        db.commit()

    def list_lesson_notes(self, db: Session, *, user_id: UUID, content_id: UUID) -> list[LessonNote]:
        return (
            db.query(LessonNote)
            .filter(LessonNote.user_id == user_id, LessonNote.content_id == content_id)
            .order_by(LessonNote.created_at.desc())
            .all()
        )

    def list_all_notes(self, db: Session, *, user_id: UUID) -> list[LessonNote]:
        return (
            db.query(LessonNote)
            .filter(LessonNote.user_id == user_id)
            .order_by(LessonNote.created_at.desc())
            .all()
        )

    # ── Likes ────────────────────────────────────────────────────────────────

    def like_count(self, db: Session, content_id: UUID) -> int:
        return db.query(func.count(LessonLike.id)).filter(LessonLike.content_id == content_id).scalar() or 0

    def is_liked(self, db: Session, *, user_id: UUID, content_id: UUID) -> bool:
        return (
            db.query(LessonLike.id)
            .filter(LessonLike.user_id == user_id, LessonLike.content_id == content_id)
            .first()
            is not None
        )

    def toggle_like(self, db: Session, *, user_id: UUID, content_id: UUID) -> bool:
        """Returns the new liked state."""
        row = (
            db.query(LessonLike)
            .filter(LessonLike.user_id == user_id, LessonLike.content_id == content_id)
            .first()
        )
        if row:
            db.delete(row)
            db.commit()
            return False
        db.add(LessonLike(user_id=user_id, content_id=content_id))
        db.commit()
        return True

    # ── Bookmarks ────────────────────────────────────────────────────────────

    def is_bookmarked(self, db: Session, *, user_id: UUID, content_id: UUID) -> bool:
        return (
            db.query(LessonBookmark.id)
            .filter(LessonBookmark.user_id == user_id, LessonBookmark.content_id == content_id)
            .first()
            is not None
        )

    def toggle_bookmark(self, db: Session, *, user_id: UUID, content_id: UUID) -> bool:
        """Returns the new bookmarked state."""
        row = (
            db.query(LessonBookmark)
            .filter(LessonBookmark.user_id == user_id, LessonBookmark.content_id == content_id)
            .first()
        )
        if row:
            db.delete(row)
            db.commit()
            return False
        db.add(LessonBookmark(user_id=user_id, content_id=content_id))
        db.commit()
        return True

    def list_saved_lessons(self, db: Session, user_id: UUID) -> list[ContentItem]:
        rows = (
            db.query(ContentItem)
            .join(LessonBookmark, LessonBookmark.content_id == ContentItem.id)
            .filter(LessonBookmark.user_id == user_id, ContentItem.status == ContentStatus.published)
            .order_by(LessonBookmark.created_at.desc())
            .all()
        )
        return rows

    # ── Content issue reports ────────────────────────────────────────────────

    def create_issue_report(self, db: Session, *, user_id: UUID, content_id: UUID,
                             section_id: Optional[UUID], reason, note: Optional[str]) -> ContentIssueReport:
        row = ContentIssueReport(
            user_id=user_id, content_id=content_id, section_id=section_id, reason=reason, note=note,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

    def get_issue_report(self, db: Session, report_id: UUID) -> Optional[ContentIssueReport]:
        return db.query(ContentIssueReport).filter(ContentIssueReport.id == report_id).first()

    def list_issue_reports(self, db: Session, content_id: UUID, *, include_all: bool = False) -> list[ContentIssueReport]:
        q = db.query(ContentIssueReport).filter(ContentIssueReport.content_id == content_id)
        if not include_all:
            q = q.filter(ContentIssueReport.status == IssueReportStatus.open)
        return q.order_by(ContentIssueReport.created_at.desc()).all()

    def update_issue_report_status(self, db: Session, report: ContentIssueReport, status: IssueReportStatus) -> ContentIssueReport:
        report.status = status
        report.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(report)
        return report

    def section_belongs_to_lesson(self, db: Session, *, section_id: UUID, content_id: UUID) -> bool:
        return (
            db.query(LessonSection.id)
            .filter(LessonSection.id == section_id, LessonSection.lesson_id == content_id)
            .first()
            is not None
        )


engagement_repository = EngagementRepository()
