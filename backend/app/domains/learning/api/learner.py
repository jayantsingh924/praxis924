# Praxis924 — learner-state API (ADR 0021): projections of the Learning State Model.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Thin by design: ALL computation lives in services/learner_state.py; these endpoints only
# serialize it. Contracts are additive-only (schema-freeze test in test_learner_state.py).

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.domains.identity.models.user import User
from app.domains.learning.services import learner_state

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


# ── Journey Schedule (ADR 0030 slice S2) ──────────────────────────────────────

@router.get("/schedule")
def get_journey_schedule(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """The next 7 days as a PROJECTION, never a plan (ADR 0030).

    Answers *"if nothing changes, what is the most reasonable recommendation over the
    next 7 days?"* — recomputed on every request, never stored. The horizon starts
    TODAY: past dates carry no recommendations (JS-1), so nothing can be missed and no
    learner is ever late. Items carry semantic `reason_codes`; Lucy turns them into
    language (JS-4). The projection changes time, never curriculum (JS-6).
    """
    from datetime import datetime, timezone

    from app.domains.learning.services.journey_scheduler import build

    s = build(db, user, datetime.now(timezone.utc))
    return {
        "policy_version": s.policy_version,
        "generated_at": s.generated_at,
        "horizon_days": s.horizon_days,
        "confidence": s.confidence,
        "study_weekdays": s.study_weekdays,
        # Observed pace for "how long remains". Only meaningful when confident — the
        # Journey stays SILENT about time otherwise rather than inventing an estimate
        # (Article V; JS-9 explanation strength matches evidence strength).
        "pace": {
            "lessons_per_active_week": s.lessons_per_active_week,
            "typical_lesson_minutes": s.typical_lesson_minutes,
        },
        "days": [
            {
                "date": d.date,
                "is_today": d.is_today,
                "items": [
                    {
                        "kind": i.kind, "title": i.title, "est_minutes": i.est_minutes,
                        "reason_codes": i.reason_codes,
                        "lesson_id": i.lesson_id, "task_id": i.task_id,
                    }
                    for i in d.items
                ],
            }
            for d in s.days
        ],
    }
