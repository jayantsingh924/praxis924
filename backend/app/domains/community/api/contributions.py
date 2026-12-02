# Praxis924 — lesson contribution API (submit + admin review).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from uuid import UUID
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ResourceNotFoundError
from app.api.deps import get_current_user, require_admin
from app.domains.identity.models.user import User
from app.domains.community.models.contributions import LessonContribution, ContributionStatus
from app.domains.curriculum.models.content import ContentItem, ContentStatus, GenerationStatus, LessonLevel
from app.domains.curriculum.repositories.content_repository import content_repository
from app.domains.identity.repositories.user_repository import user_repository
from app.integrations.email.email_service import send_contribution_reviewed_email

router = APIRouter()


# ── Schemas ───────────────────────────────────────────────────────────────────

class ContributionCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    topic: Optional[str] = Field(default=None, max_length=255)
    # LessonLevel (not free-form str): the value is copied into ContentItem.level
    # (a native enum column) on approval — an unknown value would 500 there.
    level: LessonLevel = LessonLevel.basic
    framework_id: Optional[UUID] = None
    content_markdown: str = Field(..., min_length=50)
    notes: Optional[str] = None


class ContributionOut(BaseModel):
    id: UUID
    title: str
    topic: Optional[str] = None
    level: str
    framework_id: Optional[UUID] = None
    notes: Optional[str] = None
    status: ContributionStatus
    review_feedback: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ContributionDetailOut(ContributionOut):
    content_markdown: str
    submitter_id: UUID


class ReviewDecision(BaseModel):
    feedback: Optional[str] = None


class ApproveDecision(ReviewDecision):
    framework_id: UUID = Field(..., description="Target framework to create the lesson in")


# ── Learner endpoints ─────────────────────────────────────────────────────────

@router.post("", response_model=ContributionOut, status_code=status.HTTP_201_CREATED)
def submit_contribution(
    payload: ContributionCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Submit a lesson for admin review. Any authenticated user can contribute."""
    # Validate the optional FK up front — a dangling id would IntegrityError (500).
    if payload.framework_id and not content_repository.get_framework(db, payload.framework_id):
        raise ResourceNotFoundError("Framework not found")
    row = LessonContribution(
        submitter_id=user.id,
        title=payload.title,
        topic=payload.topic,
        level=payload.level,
        framework_id=payload.framework_id,
        content_markdown=payload.content_markdown,
        notes=payload.notes,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get("/my", response_model=list[ContributionOut])
def my_contributions(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """List the current user's own submissions."""
    return (
        db.query(LessonContribution)
        .filter(LessonContribution.submitter_id == user.id)
        .order_by(LessonContribution.created_at.desc())
        .all()
    )


# ── Admin endpoints ───────────────────────────────────────────────────────────

@router.get("/admin", response_model=list[ContributionDetailOut])
def list_contributions(
    status_filter: Optional[str] = "pending",
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """List contributions filtered by status (pending / approved / rejected / all)."""
    q = db.query(LessonContribution)
    if status_filter and status_filter != "all":
        # Coerce to the enum — an arbitrary string against a native PG enum
        # column raises DataError (500) instead of returning a clean 422.
        try:
            status_enum = ContributionStatus(status_filter)
        except ValueError:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid status_filter '{status_filter}'",
            )
        q = q.filter(LessonContribution.status == status_enum)
    return q.order_by(LessonContribution.created_at.desc()).all()


@router.get("/admin/{contribution_id}", response_model=ContributionDetailOut)
def get_contribution(
    contribution_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    row = db.query(LessonContribution).filter(LessonContribution.id == contribution_id).first()
    if not row:
        raise ResourceNotFoundError("Contribution not found")
    return row


@router.post("/admin/{contribution_id}/approve", response_model=ContributionOut)
def approve_contribution(
    contribution_id: UUID,
    payload: ApproveDecision,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Approve a contribution: creates a draft ContentItem in the chosen framework."""
    row = db.query(LessonContribution).filter(LessonContribution.id == contribution_id).first()
    if not row:
        raise ResourceNotFoundError("Contribution not found")
    if row.status != ContributionStatus.pending:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Already reviewed")

    fw = content_repository.get_framework(db, payload.framework_id)
    if not fw:
        raise ResourceNotFoundError("Framework not found")

    # Create draft lesson from the contribution. Slug must be unique per framework
    # (uq_content_framework_slug) — dedupe like every other content-creation path.
    from app.core.utils import slugify
    from app.domains.curriculum.repositories.content_repository import _unique_slug
    slug = _unique_slug(db, ContentItem, slugify(row.title), filters={"framework_id": fw.id})
    lesson = ContentItem(
        framework_id=fw.id,
        title=row.title,
        slug=slug,
        topic=row.topic,
        level=row.level,
        raw_content=row.content_markdown,
        status=ContentStatus.draft,
        generation_status=GenerationStatus.pending,
        created_by=admin.id,
    )
    db.add(lesson)

    row.status = ContributionStatus.approved
    row.reviewer_id = admin.id
    row.review_feedback = payload.feedback
    row.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(row)

    submitter = user_repository.get(db, row.submitter_id)
    if submitter:
        send_contribution_reviewed_email(
            submitter.email, submitter.full_name, title=row.title, approved=True, feedback=row.review_feedback,
        )
    return row


@router.post("/admin/{contribution_id}/reject", response_model=ContributionOut)
def reject_contribution(
    contribution_id: UUID,
    payload: ReviewDecision,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Reject a contribution with optional feedback for the submitter."""
    row = db.query(LessonContribution).filter(LessonContribution.id == contribution_id).first()
    if not row:
        raise ResourceNotFoundError("Contribution not found")
    if row.status != ContributionStatus.pending:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Already reviewed")

    row.status = ContributionStatus.rejected
    row.reviewer_id = admin.id
    row.review_feedback = payload.feedback
    row.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(row)

    submitter = user_repository.get(db, row.submitter_id)
    if submitter:
        send_contribution_reviewed_email(
            submitter.email, submitter.full_name, title=row.title, approved=False, feedback=row.review_feedback,
        )
    return row
