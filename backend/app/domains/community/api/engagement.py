# Praxis924 — learner-facing lesson engagement API: notes, like/bookmark,
# discussions, and content issue reports.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from datetime import datetime, timedelta, timezone
from uuid import UUID
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import AuthorizationError, ResourceNotFoundError, ValidationError
from app.api.deps import get_current_user
from app.domains.identity.models.user import User, UserRole
from app.domains.curriculum.models.content import ContentStatus
from app.domains.curriculum.repositories.content_repository import content_repository
from app.domains.community.repositories.engagement_repository import engagement_repository
from app.domains.community.repositories.discussion_repository import discussion_repository
from app.domains.identity.repositories.user_repository import user_repository
from app.integrations.email.email_service import send_issue_report_admin_email, send_comment_reported_admin_email
from app.domains.community.schemas.engagement import NoteCreate, NoteUpdate, NoteOut, NoteWithLessonOut, LessonEngagementStateOut, IssueReportCreate, IssueReportOut
from app.domains.community.schemas.discussion import CommentCreate, CommentOut, ReportCreate
from app.domains.curriculum.schemas.content import ContentSummaryOut

router = APIRouter()

# Minimum time between a learner's comment posts — a simple spam guard. Short
# enough not to block a normal "post, then immediately reply" flow.
_COMMENT_MIN_INTERVAL_SECONDS = 2


def _require_published_lesson(db: Session, content_id: UUID):
    item = content_repository.get_content(db, content_id)
    if not item or item.status != ContentStatus.published:
        raise ResourceNotFoundError("Lesson not found")
    return item


def _validate_section(db: Session, *, section_id: UUID, content_id: UUID) -> None:
    if not engagement_repository.section_belongs_to_lesson(db, section_id=section_id, content_id=content_id):
        raise ValidationError("Section does not belong to this lesson")


def _section_label(item, section_id) -> str | None:
    if not section_id:
        return None
    section = next((s for s in item.sections if s.id == section_id), None)
    return section.section_type.value if section else None


# ── Notes ─────────────────────────────────────────────────────────────────────

@router.post("/lessons/{lesson_id}/notes", response_model=NoteOut)
def create_note(
    lesson_id: UUID, payload: NoteCreate,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    item = _require_published_lesson(db, lesson_id)
    if payload.section_id:
        _validate_section(db, section_id=payload.section_id, content_id=item.id)
    return engagement_repository.create_note(
        db, user_id=user.id, content_id=item.id, section_id=payload.section_id, content=payload.content,
    )


@router.get("/lessons/{lesson_id}/notes", response_model=list[NoteOut])
def list_lesson_notes(lesson_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return engagement_repository.list_lesson_notes(db, user_id=user.id, content_id=lesson_id)


@router.get("/notes", response_model=list[NoteWithLessonOut])
def list_my_notes(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    notes = engagement_repository.list_all_notes(db, user_id=user.id)
    out = []
    lessons_cache: dict = {}
    for n in notes:
        item = lessons_cache.get(n.content_id)
        if item is None:
            item = content_repository.get_content(db, n.content_id)
            lessons_cache[n.content_id] = item
        out.append(
            NoteWithLessonOut(
                id=n.id, content_id=n.content_id, section_id=n.section_id, content=n.content,
                created_at=n.created_at, updated_at=n.updated_at,
                lesson_title=item.title if item else "Deleted lesson",
                section_label=_section_label(item, n.section_id) if item else None,
            )
        )
    return out


@router.patch("/notes/{note_id}", response_model=NoteOut)
def update_note(
    note_id: UUID, payload: NoteUpdate,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    note = engagement_repository.get_note(db, note_id)
    if not note:
        raise ResourceNotFoundError("Note not found")
    if note.user_id != user.id:
        raise AuthorizationError("You can only edit your own notes")
    return engagement_repository.update_note(db, note, payload.content)


@router.delete("/notes/{note_id}")
def delete_note(note_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    note = engagement_repository.get_note(db, note_id)
    if not note:
        raise ResourceNotFoundError("Note not found")
    if note.user_id != user.id:
        raise AuthorizationError("You can only delete your own notes")
    engagement_repository.delete_note(db, note)
    return {"ok": True}


# ── Like / bookmark ──────────────────────────────────────────────────────────

@router.get("/lessons/{lesson_id}/state", response_model=LessonEngagementStateOut)
def get_engagement_state(lesson_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return LessonEngagementStateOut(
        liked=engagement_repository.is_liked(db, user_id=user.id, content_id=lesson_id),
        bookmarked=engagement_repository.is_bookmarked(db, user_id=user.id, content_id=lesson_id),
        like_count=engagement_repository.like_count(db, lesson_id),
    )


@router.post("/lessons/{lesson_id}/like")
def toggle_like(lesson_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _require_published_lesson(db, lesson_id)
    liked = engagement_repository.toggle_like(db, user_id=user.id, content_id=lesson_id)
    return {"liked": liked, "like_count": engagement_repository.like_count(db, lesson_id)}


@router.post("/lessons/{lesson_id}/bookmark")
def toggle_bookmark(lesson_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _require_published_lesson(db, lesson_id)
    bookmarked = engagement_repository.toggle_bookmark(db, user_id=user.id, content_id=lesson_id)
    return {"bookmarked": bookmarked}


@router.get("/lessons/saved", response_model=list[ContentSummaryOut])
def list_saved_lessons(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return engagement_repository.list_saved_lessons(db, user.id)


# ── Content issue reports ────────────────────────────────────────────────────

@router.post("/lessons/{lesson_id}/report-issue", response_model=IssueReportOut)
def report_issue(
    lesson_id: UUID, payload: IssueReportCreate,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    item = _require_published_lesson(db, lesson_id)
    if payload.section_id:
        _validate_section(db, section_id=payload.section_id, content_id=item.id)
    report = engagement_repository.create_issue_report(
        db, user_id=user.id, content_id=item.id, section_id=payload.section_id,
        reason=payload.reason, note=payload.note,
    )
    admins, _ = user_repository.list_users(db, role=UserRole.admin, is_active=True, limit=200)
    send_issue_report_admin_email(
        [a.email for a in admins],
        lesson_id=str(item.id), lesson_title=item.title, reporter_name=user.full_name,
        reason=payload.reason.value, note=payload.note,
    )
    return report


# ── Discussions ───────────────────────────────────────────────────────────────

@router.post("/lessons/{lesson_id}/comments", response_model=CommentOut)
def post_comment(
    lesson_id: UUID, payload: CommentCreate,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    item = _require_published_lesson(db, lesson_id)

    if payload.parent_id:
        parent = discussion_repository.get_comment(db, payload.parent_id)
        if not parent or parent.content_id != item.id:
            raise ResourceNotFoundError("Comment not found")
        if parent.parent_id is not None:
            raise ValidationError("Replies are single-level only — cannot reply to a reply")

    recent_cutoff = datetime.now(timezone.utc) - timedelta(seconds=_COMMENT_MIN_INTERVAL_SECONDS)
    from app.domains.community.models.engagement import DiscussionComment
    too_recent = (
        db.query(DiscussionComment.id)
        .filter(DiscussionComment.user_id == user.id, DiscussionComment.created_at >= recent_cutoff)
        .first()
    )
    if too_recent:
        raise ValidationError("You're posting too quickly — please wait a moment")

    comment = discussion_repository.create_comment(
        db, user_id=user.id, content_id=item.id, content=payload.content, parent_id=payload.parent_id,
    )
    comment.replies = []
    return comment


@router.get("/lessons/{lesson_id}/comments", response_model=list[CommentOut])
def list_comments(lesson_id: UUID, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return discussion_repository.list_thread(db, lesson_id)


@router.post("/comments/{comment_id}/report")
def report_comment(
    comment_id: UUID, payload: ReportCreate,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    comment = discussion_repository.get_comment(db, comment_id)
    if not comment:
        raise ResourceNotFoundError("Comment not found")
    is_new_report = discussion_repository.report_comment(db, user_id=user.id, comment_id=comment_id, reason=payload.reason)
    if is_new_report:
        lesson = content_repository.get_content(db, comment.content_id)
        comment_author = user_repository.get(db, comment.user_id)
        admins, _ = user_repository.list_users(db, role=UserRole.admin, is_active=True, limit=200)
        send_comment_reported_admin_email(
            [a.email for a in admins],
            lesson_id=str(comment.content_id),
            lesson_title=lesson.title if lesson else "Unknown lesson",
            reporter_name=user.full_name,
            comment_author_name=comment_author.full_name if comment_author else "Unknown user",
            comment_content=comment.content,
            reason=payload.reason,
        )
    return {"ok": True}
