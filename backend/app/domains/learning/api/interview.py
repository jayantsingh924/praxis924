# Praxis924 — mock technical interview (stateless turns; no DB tables).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.domains.identity.models.user import User
from app.domains.learning.models.goal import GoalTarget
from app.domains.learning.models.interview import InterviewSession
from app.domains.learning.schemas.interview import (
    InterviewAnswerIn, InterviewSessionOut, InterviewStartIn, InterviewTurnOut,
)
from app.domains.learning.services.goal_path_service import goal_path_service
from app.integrations.ai.llm_service import llm_service
from app.domains.curriculum.schemas.content import InterviewTurnRequest, InterviewTurnResponse

router = APIRouter()

_PERSISTED_QUESTIONS = 5


def _out(session: InterviewSession) -> InterviewSessionOut:
    history = list(session.history or [])
    return InterviewSessionOut(
        id=session.id, goal_id=session.goal_id, subject=session.subject,
        focus_skill=session.focus_skill, level=session.level, status=session.status,
        total_questions=session.total_questions,
        answered_questions=sum(1 for row in history if row.get("role") == "user"),
        history=history, score=session.score, feedback=session.feedback,
        created_at=session.created_at, completed_at=session.completed_at,
    )


def _prompt_subject(session: InterviewSession) -> str:
    if session.focus_skill:
        return f"{session.subject}; focus skill: {session.focus_skill}"
    return session.subject


def _owned_session(db: Session, user_id: UUID, session_id: UUID) -> InterviewSession:
    row = db.query(InterviewSession).filter(
        InterviewSession.id == session_id, InterviewSession.user_id == user_id,
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Interview session not found")
    return row


@router.post("/sessions", response_model=InterviewTurnOut, status_code=status.HTTP_201_CREATED)
def start_persisted_interview(
    payload: InterviewStartIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goal = None
    if payload.goal_id:
        goal = db.query(GoalTarget).filter(
            GoalTarget.id == payload.goal_id, GoalTarget.user_id == current_user.id,
            GoalTarget.status == "active",
        ).first()
        if goal is None:
            raise HTTPException(status_code=404, detail="Active goal not found")
    else:
        goal = goal_path_service.active_for_user(db, current_user.id)

    focus_skill = None
    subject = payload.subject or "Software Engineering"
    if goal is not None:
        subject = goal.title
        path = goal_path_service.build_path(db, goal=goal)
        focus_skill = next((item.get("skill_name") for item in path["path"]
                            if item.get("action") in {"learn", "validate"} and item.get("skill_name")), None)
        if focus_skill is None:
            focus_skill = next((item.get("mapped_skill_name") for item in path["requirements"]
                                if item.get("mapped_skill_name")), None)

    question = llm_service.interview_question(
        subject=f"{subject}; target skill: {focus_skill}" if focus_skill else subject,
        level=payload.level, history=[], qnum=1, total=_PERSISTED_QUESTIONS,
    )
    session = InterviewSession(
        user_id=current_user.id, goal_id=goal.id if goal else None,
        subject=subject, focus_skill=focus_skill, level=payload.level,
        total_questions=_PERSISTED_QUESTIONS,
        history=[{"role": "assistant", "content": question}],
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return InterviewTurnOut(session=_out(session), done=False, question=question)


@router.post("/sessions/{session_id}/answers", response_model=InterviewTurnOut)
def answer_persisted_interview(
    session_id: UUID,
    payload: InterviewAnswerIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = _owned_session(db, current_user.id, session_id)
    if session.status != "in_progress":
        raise HTTPException(status_code=409, detail="Interview session is already complete")
    history = list(session.history or [])
    history.append({"role": "user", "content": payload.answer.strip()})
    answered = sum(1 for row in history if row.get("role") == "user")

    if answered >= session.total_questions:
        result = llm_service.interview_evaluate(
            subject=_prompt_subject(session), level=session.level, history=history,
        )
        session.score = result["score"]
        session.feedback = result["feedback"]
        session.status = "completed"
        session.completed_at = datetime.now(timezone.utc)
        session.history = history
        db.add(session)
        db.commit()
        db.refresh(session)
        return InterviewTurnOut(session=_out(session), done=True, score=session.score, feedback=session.feedback)

    question = llm_service.interview_question(
        subject=_prompt_subject(session), level=session.level, history=history,
        qnum=answered + 1, total=session.total_questions,
    )
    history.append({"role": "assistant", "content": question})
    session.history = history
    db.add(session)
    db.commit()
    db.refresh(session)
    return InterviewTurnOut(session=_out(session), done=False, question=question)


@router.get("/sessions", response_model=list[InterviewSessionOut])
def list_interview_sessions(
    limit: int = Query(default=20, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (db.query(InterviewSession).filter(InterviewSession.user_id == current_user.id)
            .order_by(InterviewSession.created_at.desc()).limit(limit).all())
    return [_out(row) for row in rows]


@router.get("/sessions/{session_id}", response_model=InterviewSessionOut)
def get_interview_session(
    session_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _out(_owned_session(db, current_user.id, session_id))

# Number of questions per interview session.
_TOTAL_QUESTIONS = 3


@router.post("/turn", response_model=InterviewTurnResponse)
def interview_turn(payload: InterviewTurnRequest, _: User = Depends(get_current_user)):
    """Drive a mock interview one turn at a time. The client holds the transcript
    and replays it each call (stateless). After `_TOTAL_QUESTIONS` answers, the
    interview is scored.

    `history` is the prior transcript: assistant = interviewer question,
    user = candidate answer.
    """
    history = [{"role": m.role, "content": m.content} for m in payload.history]
    answered = sum(1 for m in history if m["role"] == "user")

    if answered >= _TOTAL_QUESTIONS:
        result = llm_service.interview_evaluate(
            subject=payload.subject, level=payload.level, history=history,
        )
        return InterviewTurnResponse(
            done=True, qnum=_TOTAL_QUESTIONS, total=_TOTAL_QUESTIONS,
            score=result["score"], feedback=result["feedback"],
        )

    qnum = answered + 1
    question = llm_service.interview_question(
        subject=payload.subject, level=payload.level,
        history=history, qnum=qnum, total=_TOTAL_QUESTIONS,
    )
    return InterviewTurnResponse(done=False, qnum=qnum, total=_TOTAL_QUESTIONS, message=question)
