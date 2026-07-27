# Praxis924 — Lucy presence API (ADR 0020). Read-only, learner-scoped.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
"""The first frontend-facing Lucy surface: one endpoint the single Lucy component pulls for
its evolving state (`lead` + content). Read-only (L1/L8 — Lucy reads Mentor OS, never writes).
The learner is bound from the auth token, never a parameter (L2 / Spec 9 INV-63). Ambient —
no Restraint gate (presence, not a push).
"""
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.services.mentor_delivery import mentor_delivery, DASHBOARD, LEARN, PROGRESS

router = APIRouter()

_SURFACES = {DASHBOARD, LEARN, PROGRESS}


class PresenceItemOut(BaseModel):
    skill_id: str
    skill_name: str
    kind: str
    reason: str
    est_minutes: int
    lesson_id: str = ""
    lesson_title: str = ""
    # Optional practice challenge for this skill (add-challenge-skill-evidence). Empty when
    # no published + generated challenge exists — the card degrades to the lesson link.
    challenge_id: str = ""
    challenge_title: str = ""
    challenge_lesson_id: str = ""


class ContinuityNoteOut(BaseModel):
    kind: str
    text_seed: str


class MentorPresenceOut(BaseModel):
    surface: str
    lead: str                       # the one facet Lucy surfaces now
    warming_up: bool
    greeting_seed: str
    today_focus: List[PresenceItemOut]
    est_minutes: int
    encouragement: str
    continuity: List[ContinuityNoteOut]


@router.get("/presence", response_model=MentorPresenceOut)
def get_presence(
    surface: str = Query(DASHBOARD),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Lucy's evolving presence for a surface (dashboard|learn|progress). Dormant today —
    returns `warming_up` until content is skill-tagged."""
    if surface not in _SURFACES:
        surface = DASHBOARD
    p = mentor_delivery.get_presence(db, user.id, surface, datetime.now(timezone.utc))
    return MentorPresenceOut(
        surface=p.surface, lead=p.lead, warming_up=p.warming_up, greeting_seed=p.greeting_seed,
        today_focus=[PresenceItemOut(**vars(i)) for i in p.today_focus],
        est_minutes=p.est_minutes, encouragement=p.encouragement,
        continuity=[ContinuityNoteOut(**vars(c)) for c in p.continuity],
    )
