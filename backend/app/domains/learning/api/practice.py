# Praxis924 — Topic Practice API (Practice Engine V2, slice 1). Read-only, learner-scoped.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Skill-first practice discovery (OpenSpec add-topic-practice). Thin router over
`practice_service`; the learner is bound from the auth token, never a parameter. Both
responses carry the TP-8 snapshot (policy_version + generated_at). Response shapes are a
public learner contract — additive-only evolution, schema-freeze-tested."""
from datetime import datetime
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.domains.identity.models.user import User
from app.domains.learning.services import practice_service

router = APIRouter()


class PracticeSkillOut(BaseModel):
    skill_id: str
    slug: str
    name: str
    description: str
    state: str            # unknown | weak | developing | strong
    rung: str             # silent | soft | firm | mastery
    provisional: bool
    attempts: int
    eligible_challenges: int
    solved_challenges: int
    reason_codes: List[str]   # TP-7 vocabulary — facts; copy is the frontend's job


class PracticeSkillsIndexOut(BaseModel):
    policy_version: str
    generated_at: datetime
    skills: List[PracticeSkillOut]


class PracticeChallengeOut(BaseModel):
    challenge_id: str
    title: str
    difficulty: str
    lesson_id: str
    lesson_title: str
    solved: bool
    attempts: int


class PracticeTopicOut(BaseModel):
    policy_version: str
    generated_at: datetime
    skill: PracticeSkillOut
    challenges: List[PracticeChallengeOut]


@router.get("/skills", response_model=PracticeSkillsIndexOut)
def practice_skills_index(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Every canonical skill with at least one eligible (published + generated) challenge,
    annotated with the caller's evidence state and reason codes. Scoped to the caller's
    active track (audit S4) — unscoped only when no track resolves."""
    from app.domains.learning.services import track_scope
    return practice_service.skills_index(db, user.id, scope=track_scope.resolve(db, user))


@router.get("/skills/{skill_id}", response_model=PracticeTopicOut)
def practice_topic_detail(
    skill_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """One topic's eligible challenges in the ratified order (unsolved-first → difficulty
    → deterministic tie), annotated with the caller's solved/attempt stats."""
    return practice_service.topic_detail(db, user.id, skill_id)
