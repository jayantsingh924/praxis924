# Praxis924 — learner-state API (ADR 0018): projections of the Learning State Model.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
#
# Thin by design: ALL computation lives in services/learner_state.py; these endpoints only
# serialize it. Contracts are additive-only (schema-freeze test in test_learner_state.py).

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.services import learner_state

router = APIRouter()


@router.get("/state")
def get_state(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The one composite Learning State (track, resume, scoped progress, xp, streak,
    unlocks, recommendations)."""
    return learner_state.state(db, user)


@router.get("/resume")
def get_resume(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The canonical Resume object — the ONLY continue/resume source for every surface."""
    return learner_state.resume(db, user.id)
