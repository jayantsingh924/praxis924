# Praxis924 - Goal-to-Path P0 API.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.goal_path import GoalPathFromJDRequest, GoalPathOut
from app.services.goal_path_service import goal_path_service

router = APIRouter()


@router.post("/jd", response_model=GoalPathOut)
def create_goal_path_from_jd(
    payload: GoalPathFromJDRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goal = goal_path_service.create_from_jd(
        db, user_id=current_user.id, jd_text=payload.jd_text, title=payload.title,
    )
    return goal_path_service.build_path(db, goal=goal)


@router.get("/current", response_model=GoalPathOut)
def get_current_goal_path(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goal = goal_path_service.latest_for_user(db, current_user.id)
    if goal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No goal path has been created yet")
    return goal_path_service.build_path(db, goal=goal)
