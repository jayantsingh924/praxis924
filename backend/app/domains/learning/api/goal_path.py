# Praxis924 - Goal-to-Path P0 API.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.domains.identity.models.user import User
from app.domains.learning.schemas.goal_path import GoalAnalysisOut, GoalPathFromJDRequest, GoalPathOut
from app.engine import get_engine

router = APIRouter()


@router.post("/analyze", response_model=GoalAnalysisOut)
def analyze_jd(
    payload: GoalPathFromJDRequest,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Read a JD and report the requirements Praxis detected. PERSISTS NOTHING.

    Split out from /jd so the learner reviews what was detected before a target exists:
    abandoning the flow at that point must not leave a stored goal behind, and a learner
    who sees the requirements first can tell whether Praxis understood the role at all."""
    return get_engine().path_planner.analyze(db, jd_text=payload.jd_text, title=payload.title)


@router.post("/intent", response_model=GoalPathOut)
def create_goal_path_from_intent(
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """THE onboarding entry point: an outcome becomes an active goal and a journey.

    Four intents, one destination. `interview_prep` / `job_switch` / `certification` supply
    text (a JD or an exam syllabus); `skill_enhancement` supplies a technology, and its
    requirements come from the content graph rather than from a synthesised job description —
    "get better at Python" should never be turned into a fake JD.

    Everything downstream is untouched: this creates a `GoalTarget`, and the Goal Engine,
    Journey Authority, Diagnostic and Mentor OS consume it exactly as they already do.
    """
    goal = get_engine().path_planner.create_from_intent(
        db,
        user_id=current_user.id,
        goal_type=str(payload.get("goal_type") or "").strip(),
        title=payload.get("title"),
        source_text=payload.get("source_text"),
        technology_slug=payload.get("technology_slug"),
    )
    return get_engine().path_planner.build_path(db, goal=goal)


@router.post("/jd", response_model=GoalPathOut)
def create_goal_path_from_jd(
    payload: GoalPathFromJDRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Setting a goal REPLACES the active one (the service archives it) — "Change Goal",
    # not "add a second journey".
    goal = get_engine().path_planner.create_from_jd(
        db, user_id=current_user.id, jd_text=payload.jd_text, title=payload.title,
        goal_type=payload.goal_type,
    )
    return get_engine().path_planner.build_path(db, goal=goal)


@router.get("/current", response_model=GoalPathOut)
def get_current_goal_path(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goal = get_engine().path_planner.active_for_user(db, current_user.id)
    if goal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active goal has been set yet")
    return get_engine().path_planner.build_path(db, goal=goal)
