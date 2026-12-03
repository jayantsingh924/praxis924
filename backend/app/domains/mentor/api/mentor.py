# Praxis924 — Lucy presence API (ADR 0020). Read-only, learner-scoped.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The first frontend-facing Lucy surface: one endpoint the single Lucy component pulls for
its evolving state (`lead` + content). Read-only (L1/L8 — Lucy reads Mentor OS, never writes).
The learner is bound from the auth token, never a parameter (L2 / Spec 9 INV-63). Ambient —
no Restraint gate (presence, not a push).
"""
from datetime import datetime, timezone
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.domains.identity.models.user import User
from app.domains.mentor.services.mentor_delivery import mentor_delivery, DASHBOARD, LEARN, PROGRESS, PRACTICE

router = APIRouter()

_SURFACES = {DASHBOARD, LEARN, PROGRESS, PRACTICE}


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
    # S4-2 (additive): this item's skill already moved into a progressed state.
    progressed: bool = False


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


class LessonContextSkillOut(BaseModel):
    skill_id: str
    slug: str
    name: str
    state: str
    rung: str
    provisional: bool
    attempts: int
    reason_codes: List[str]


class LessonContextChallengeOut(BaseModel):
    challenge_id: str
    title: str


class LessonContextOut(BaseModel):
    policy_version: str
    generated_at: datetime
    lesson_id: str
    # Completion State Machine (contract 2026-07-31): the canonical derived state,
    # so Lucy surfaces read the same truth as the lesson/practice pages.
    lesson_state: str = "unread"
    lesson_state_confidence: str = ""
    challenge_proven: bool = False
    skills: List[LessonContextSkillOut]
    challenge: LessonContextChallengeOut | None = None


@router.get("/lesson-context/{lesson_id}", response_model=LessonContextOut)
def lesson_context(
    lesson_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Lucy's lesson-surface context (Lucy Everywhere S2): the lesson's taught skills with
    the caller's evidence state + the lesson's first practicable challenge. Read-only."""
    from app.domains.learning.services import practice_service
    return practice_service.lesson_context(db, user.id, lesson_id)


class NarrativeAdvancedOut(BaseModel):
    skill_id: str
    name: str
    correct_attempts: int


class NarrativeNeedsOut(BaseModel):
    skill_id: str
    name: str
    state: str
    reason_codes: List[str]


class NarrativeOut(BaseModel):
    advanced: List[NarrativeAdvancedOut]
    needs_evidence: List[NarrativeNeedsOut]


class ReadinessOut(BaseModel):
    technology: str
    value: float
    skill_count: int


class DigestOut(BaseModel):
    attempts: int
    correct: int
    challenges_passed: int
    skills_practiced: int
    active_days: int


class MentorHomeOut(BaseModel):
    policy_version: str
    generated_at: datetime
    narrative: NarrativeOut
    readiness: ReadinessOut | None = None
    digest: DigestOut | None = None


class TimelineEntryOut(BaseModel):
    kind: str
    occurred_at: datetime
    title_seed: str
    skill_id: str = ""
    lesson_id: str = ""
    # Audit S5 (additive): the entry's home technology, so the client can label history
    # from another track instead of letting it read as current guidance. Empty when the
    # entry has no lesson anchor.
    technology_slug: str = ""
    technology_name: str = ""


class MentorTimelineOut(BaseModel):
    policy_version: str
    generated_at: datetime
    entries: List[TimelineEntryOut]


@router.get("/timeline", response_model=MentorTimelineOut)
def mentor_timeline(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """The mentor relationship's visible history (Lucy Everywhere S4) — read-only
    composition over recorded events, first-time challenge solves, and readiness
    updates. Grouping is a presentation concern; the API is the pure record."""
    now = datetime.now(timezone.utc)
    entries = mentor_delivery.get_timeline(db, user.id, now)
    return MentorTimelineOut(
        policy_version="mentor-timeline-v1", generated_at=now,
        entries=[TimelineEntryOut(**vars(e)) for e in entries],
    )


@router.get("/home", response_model=MentorHomeOut)
def mentor_home(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """The Mentor Dashboard payload (Lucy Everywhere S3): weekly narrative facts, D-4
    technology readiness, deterministic weekly digest. Read-only composition; the only
    write is the re-derivable readiness cache row."""
    from app.domains.mentor.services import mentor_home as mh
    return mh.home(db, user, datetime.now(timezone.utc))


class BecauseOut(BaseModel):
    observation_id: str
    statement_seed: str
    evidence_refs: List[str]


class RecommendationOut(BaseModel):
    action: str
    label: str
    skill_id: str
    skill_name: str
    est_minutes: int
    because: List[BecauseOut]


class RecommendationsOut(BaseModel):
    policy_version: str
    generated_at: datetime
    recommendations: List[RecommendationOut]


class ObservationOut(BaseModel):
    id: str
    kind: str
    skill_id: str
    skill_name: str
    statement_seed: str
    confidence: str
    evidence_count: int
    generated_at: datetime


class ObservationsOut(BaseModel):
    policy_version: str
    generated_at: datetime
    observations: List[ObservationOut]


@router.get("/observations", response_model=ObservationsOut)
def list_observations(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """The learner's ACTIVE observations (ADR 0024 D3/D5) — the Mentor Notes payload.
    Refreshes first so the list reflects the evidence as of now. This IS the C4
    inspection surface: everything the engine currently believes it has observed,
    with confidence and evidence volume attached."""
    from app.domains.mentor.models.mentor_observation import MentorObservation
    from app.domains.mentor.services import observation_engine as obs
    from app.domains.learning.services import track_scope

    now = datetime.now(timezone.utc)
    obs.refresh_observations(db, user.id, now)
    rows = (
        db.query(MentorObservation)
        .filter(
            MentorObservation.user_id == user.id,
            MentorObservation.dismissed_at.is_(None),
            MentorObservation.resolved_at.is_(None),
        )
        .order_by(MentorObservation.generated_at.desc())
        .all()
    )
    # Learner State Consumer Audit S1 (owner ruling 2026-08-04): guidance shows only
    # track-RELEVANT skills. Read-time filter — the persisted observation rows are
    # evidence, survive untouched, and resurface on switch-back. The engine itself stays
    # track-blind on purpose (it materializes patterns over evidence; presenting them is
    # a delivery concern).
    scope = track_scope.resolve(db, user)
    rows = [o for o in rows if scope.allows(o.skill_id)]
    return ObservationsOut(
        policy_version=obs.policy_version(), generated_at=now,
        observations=[
            ObservationOut(
                id=str(o.id), kind=o.kind, skill_id=str(o.skill_id) if o.skill_id else "",
                skill_name=o.skill_name, statement_seed=o.statement_seed,
                confidence=o.confidence, evidence_count=len(o.evidence_refs or []),
                generated_at=o.generated_at,
            )
            for o in rows
        ],
    )


@router.post("/observations/{observation_id}/dismiss")
def dismiss_observation(
    observation_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Learner refusal (C4): a dismissed observation never resurfaces and drops out
    of every recommendation `because` chain. Only the owner can dismiss their own."""
    from app.core.exceptions import ResourceNotFoundError
    from app.domains.mentor.services import observation_engine as obs

    if not obs.dismiss(db, user.id, observation_id):
        raise ResourceNotFoundError("Observation not found")
    return {"ok": True}


@router.get("/recommendations", response_model=RecommendationsOut)
def get_recommendations(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Derived on read, never stored (ADR 0024 D4). Every recommendation carries its
    full because-chain down to attempt ids (D8) — 'based on what, exactly?' is always
    answerable from the payload."""
    from app.domains.mentor.services import observation_engine as obs
    from app.domains.learning.services import track_scope

    now = datetime.now(timezone.utc)
    recs = obs.recommendations(db, user.id, now)
    # Audit S1 — same read-time scope as /observations, so the Mentor Notes card and its
    # "Practice it now" CTA can never disagree about which skills are in play.
    scope = track_scope.resolve(db, user)
    recs = [r for r in recs if scope.allows(r.skill_id)]
    return RecommendationsOut(
        policy_version=obs.policy_version(), generated_at=now,
        recommendations=[
            RecommendationOut(
                action=r.action, label=r.label, skill_id=r.skill_id,
                skill_name=r.skill_name, est_minutes=r.est_minutes,
                because=[BecauseOut(**vars(b)) for b in r.because],
            )
            for r in recs
        ],
    )


class MissionItemOut(BaseModel):
    id: str
    kind: str                       # continue | recommendation | review
    title: str
    because: str                    # REQUIRED (ADR 0025 D3) — renderers phrase the seed
    est_minutes: int
    skippable: bool = True          # always true (D3)
    unlocks: str = ""               # empty until LJX-R4 curriculum metadata exists
    act: str = ""                   # item 1 only — the Journey Authority's act verbatim
    lesson_id: str = ""
    challenge_id: str = ""
    challenge_lesson_id: str = ""   # the challenge's own lesson — the practice route
    skill_id: str = ""
    state: str = "pending"          # pending | done | skipped


class EvidenceGoalsOut(BaseModel):
    done: int
    total: int


class MissionReflectionOut(BaseModel):
    """A5 (D8): present only when every item is done/skipped. Facts the composer is
    bound by — never content promises."""
    reviews_due_tomorrow: int = 0


class MissionOut(BaseModel):
    policy_version: str
    generated_at: datetime
    day: str                        # UTC day the mission is pinned to
    warming_up: bool
    headline_seed: str
    reason_seed: str
    budget_minutes: int             # internal cap — the LABEL is what renders (owner Q3)
    budget_label: str               # light | normal | focused | deep
    evidence_goals: EvidenceGoalsOut
    items: List[MissionItemOut]
    reflection: MissionReflectionOut | None = None


@router.get("/mission", response_model=MissionOut)
def get_mission(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Today's Mission (LJX Phase A / ADR 0025) — ONE planner, many renderers. Derived
    on read, day-pinned, no stored table (D1). Item 1 IS the Journey Authority's act,
    so this list and the dashboard's Journey card cannot disagree by construction."""
    from app.domains.learning.services.mission_composer import mission_composer

    m = mission_composer.compose(db, user, datetime.now(timezone.utc))
    return MissionOut(
        policy_version=m.policy_version, generated_at=m.generated_at,
        day=m.day.isoformat(), warming_up=m.warming_up,
        headline_seed=m.headline_seed, reason_seed=m.reason_seed,
        budget_minutes=m.budget_minutes, budget_label=m.budget_label,
        evidence_goals=EvidenceGoalsOut(**m.evidence_goals),
        items=[MissionItemOut(**vars(i)) for i in m.items],
        reflection=MissionReflectionOut(**m.reflection) if m.reflection is not None else None,
    )


@router.post("/mission/items/{item_id}/skip")
def skip_mission_item(
    item_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Decline one mission item for today — a SIGNAL, never an error (D3/P1). 'Done' has
    no endpoint on purpose: done derives from evidence (D9), it is never posted."""
    from app.core.exceptions import ResourceNotFoundError
    from app.domains.learning.services.mission_composer import mission_composer

    if not mission_composer.skip_item(db, user, datetime.now(timezone.utc), item_id):
        raise ResourceNotFoundError("Mission item not found")
    return {"ok": True}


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
