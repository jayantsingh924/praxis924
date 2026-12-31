# Praxis924 — mock interview API. The rules live in interview_service.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.domains.identity.models.user import User
from app.domains.learning.schemas.interview import (
    InterviewAnswerIn, InterviewSessionOut, InterviewStartIn, InterviewSummaryOut, InterviewTrackOut,
)
from app.domains.learning.services import interview_service

router = APIRouter()


@router.get("/options", response_model=list[InterviewTrackOut])
def interview_options(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """What this learner can be interviewed on. Empty means nothing is finished yet."""
    return interview_service.options(db, user.id)


@router.post("/sessions", response_model=InterviewSessionOut, status_code=status.HTTP_201_CREATED)
def start_interview(payload: InterviewStartIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Write a new interview from finished lessons. Replaces one still in progress."""
    session = interview_service.start(db, user.id, technology_id=payload.technology_id, framework_id=payload.framework_id)
    return interview_service.describe(session)


@router.get("/sessions", response_model=list[InterviewSummaryOut])
def list_interviews(
    limit: int = Query(default=20, ge=1, le=50),
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    return [interview_service.describe(s) for s in interview_service.history(db, user.id, limit)]


@router.get("/sessions/{session_id}", response_model=InterviewSessionOut)
def get_interview(session_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return interview_service.describe(interview_service.get_owned(db, user.id, session_id))


@router.post("/sessions/{session_id}/questions/{question_id}/answer", response_model=InterviewSessionOut)
def answer_question(
    session_id: UUID, question_id: UUID, payload: InterviewAnswerIn,
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    """Answer or skip the current question. The last answer completes and scores the interview."""
    session = interview_service.answer(
        db, user.id, session_id, str(question_id), response=payload.response.strip(), skip=payload.skip,
    )
    return interview_service.describe(session)


@router.post("/sessions/{session_id}/abandon", status_code=status.HTTP_204_NO_CONTENT)
def abandon_interview(session_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    interview_service.abandon(db, user.id, session_id)
