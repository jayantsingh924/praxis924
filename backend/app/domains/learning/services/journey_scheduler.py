# Praxis924 — Plan Projection: projects Mentor OS recommendations onto time (ADR 0030, S2).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""**The projection may change TIME, never CURRICULUM (JS-6).**

Journey Authority changes *where the learner is*. Mentor OS changes *what is
recommended*. This module only decides *which day* those recommendations appear on. Two
learners on the same roadmap at the same position get the IDENTICAL sequence — only the
dates and density differ. If that ever stops being true, the projection has become a
second planner, which is the failure ADR 0030 exists to prevent.

**Named a projection, not a scheduler** (ADR 0030 Amendment 1): it builds no schedule of
its own, so the name states the constraint the module must never break. Learner-facing,
this surface is **"Your Plan"** (D10).

Bound by:
- **Projection, never a plan (D5).** It answers *"if nothing changes, what is the most
  reasonable recommendation over the next 7 days?"* — recomputed on every request,
  never stored (D2).
- **JS-1 — the past carries no recommendations.** The horizon starts TODAY. Nothing is
  ever assigned to a past date, so nothing can be missed and no learner is ever late.
- **D6f — the priority order is an invariant**, written here, not hidden in code:
  due reviews → current lesson → checkpoint → next lessons.
- **Real objects only.** Every item references a lesson / review / roadmap checkpoint the
  learner can actually open. No synthetic activities, no generated task ids.
- **JS-4 — reason_codes, not prose.** The API stays semantic; Lucy turns codes into
  language (ADR 0026).
"""
import json
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Dict, List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.domains.curriculum.models.content import ContentItem
from app.domains.learning.models.progress import LessonProgress, ReviewSchedule
from app.domains.identity.models.user import User
from app.domains.learning.services import velocity_service as lcs

POLICY_VERSION = "plan-projection-v1"

HORIZON_DAYS = 7            # owner lock-in (D8b)
DEFAULT_ITEMS_PER_DAY = 1   # cold start: one meaningful thing, never a pile
MAX_ITEMS_PER_DAY = 3       # a projection is a suggestion, not a shift roster
REVIEW_MINUTES = 5

# Item kinds — each maps to a REAL object the learner can open.
REVIEW, LESSON, CHECKPOINT = "review", "lesson", "checkpoint"

# JS-4 reason codes (semantic; Lucy phrases them).
R_REVIEW_DUE = "REVIEW_DUE"
R_CURRENT_LESSON = "CURRENT_LESSON"
R_NEXT_IN_SEQUENCE = "NEXT_IN_SEQUENCE"
R_CURRENT_PATH = "CURRENT_PATH"
R_CHECKPOINT_AFTER_LESSONS = "CHECKPOINT_AFTER_LESSONS"
R_MATCHES_LEARNER_RHYTHM = "MATCHES_LEARNER_RHYTHM"
R_USING_STATED_PREFERENCE = "USING_STATED_PREFERENCE"


@dataclass
class ScheduleItem:
    kind: str                       # review | lesson | checkpoint
    title: str
    est_minutes: int
    reason_codes: List[str] = field(default_factory=list)
    lesson_id: str = ""             # real object — a lesson the learner can open
    task_id: str = ""               # real roadmap task id (checkpoints); never invented


@dataclass
class ScheduleDay:
    date: str                       # ISO, always today or later (JS-1)
    is_today: bool
    items: List[ScheduleItem] = field(default_factory=list)


@dataclass
class PlanProjection:
    policy_version: str
    generated_at: datetime
    horizon_days: int
    confidence: str                 # capacity confidence — warming_up | confident
    study_weekdays: List[int]       # the rhythm this projection assumes
    # Observed pace, surfaced so a caller can answer "how long remains" WITHOUT
    # re-deriving it (a second deriver is the defect class). Meaningless while
    # `confidence == warming_up` — callers must then stay silent rather than guess
    # (JS-9: explanation strength matches evidence strength).
    lessons_per_active_week: float = 0.0
    typical_lesson_minutes: int = 0
    days: List[ScheduleDay] = field(default_factory=list)


def _roadmap_sequence(user: User, goal_first: bool) -> List[dict]:
    """The learner's roadmap tasks in curriculum order, unfinished ones only.

    This is the SEQUENCE — the projection never reorders it (JS-6). Weeks are ordinal and
    already ordered; tasks within a week keep their authored order.

    GOAL SCOPE (2026-08-27): `roadmap_data` is the LEGACY track roadmap and knows nothing
    about an active goal — same defect class as the Dashboard/Mission leaks found the same
    day. Suppressed entirely when a goal owns the journey, matching the precedent `/journey`'s
    Fold 2 already set (`buildExplorer(goalFirst ? [] : weeks, ...)`): the goal's own path
    already has an order via `goal_path_service`, and the legacy roadmap has nothing
    goal-aware to add."""
    if goal_first or not user.roadmap_data:
        return []
    try:
        raw = json.loads(user.roadmap_data)
    except Exception:
        return []
    weeks = raw.get("weeks", raw) if isinstance(raw, dict) else raw
    out: List[dict] = []
    for week in weeks or []:
        for task in week.get("tasks", []) or []:
            if task.get("status") != "completed":
                out.append(task)
    return out


def _study_dates(start: date, weekdays: List[int], horizon: int) -> List[date]:
    """The next `horizon` days that match the learner's rhythm — TODAY ALWAYS INCLUDED.

    Today is included whatever the rhythm says: the mission exists today regardless, and
    a calendar that skips today would read as "nothing for you" on a day the learner
    actually opened the app."""
    days = [start + timedelta(days=i) for i in range(horizon)]
    if not weekdays:
        return days                                   # flexible: every day is a candidate
    return [d for d in days if d.weekday() in weekdays or d == start]


def build(db: Session, user: User, now: Optional[datetime] = None) -> PlanProjection:
    """Project Mentor OS's recommendations onto the next 7 days. Derived on read."""
    now = now or datetime.now(timezone.utc)
    today = now.astimezone(timezone.utc).date()
    horizon_end = today + timedelta(days=HORIZON_DAYS - 1)

    # GOAL SCOPE beats track scope (2026-08-27) — same rule `mission_composer` and
    # `current_journey.is_on_journey` already apply, extended to this fourth surface. Found
    # in the browser: a learner who redid onboarding from Skill Enhancement/Python into a new
    # goal still saw "Next up: Request Bodies with Pydantic" (an old FastAPI review) on their
    # goal's own `/journey` page — this module had never been swept for the leak class the
    # Dashboard and Mission Composer were fixed for the same day.
    from app.domains.learning.services import current_journey as _cj
    journey = _cj.resolve(db, user, now)
    goal_first = journey["kind"] == _cj.KIND_GOAL
    goal_lesson_ids = {UUID(x) for x in (journey.get("lesson_ids") or []) if x} if goal_first else None

    capacity = lcs.observe(db, user.id, now)

    # Rhythm: observed behaviour once confident (JS-2), else the stated preference.
    # `study_preference` is not a column yet (it arrives with the onboarding slice) —
    # until then the honest default is Flexible: every day is a candidate.
    if capacity.is_confident and capacity.study_weekdays:
        weekdays = capacity.study_weekdays
        rhythm_reason = R_MATCHES_LEARNER_RHYTHM
    else:
        weekdays = []
        rhythm_reason = R_USING_STATED_PREFERENCE

    per_day = DEFAULT_ITEMS_PER_DAY
    if capacity.is_confident and capacity.study_weekdays:
        # Density follows observed pace, clamped. A burst cannot turn the plan into a
        # quota, and a slowdown cannot starve it to nothing (JS-2 failure modes).
        weekly = max(1.0, capacity.lessons_per_active_week)
        per_day = max(1, min(MAX_ITEMS_PER_DAY, round(weekly / max(1, len(weekdays)))))

    dates = _study_dates(today, weekdays, HORIZON_DAYS)

    # ── Priority 1: due reviews — real, genuinely dated facts ────────────────────────
    reviews_by_date: Dict[date, List[ScheduleItem]] = {}
    review_q = (
        db.query(ReviewSchedule.next_review_date, ContentItem.id, ContentItem.title)
        .join(ContentItem, ContentItem.id == ReviewSchedule.lesson_id)
        .filter(ReviewSchedule.user_id == user.id,
                ReviewSchedule.next_review_date <= horizon_end)
    )
    if goal_first:
        # Empty goal_lesson_ids (goal has no lessons yet) must still exclude everything,
        # never fall through to "no scope" — `.in_(())` does that correctly.
        review_q = review_q.filter(ContentItem.id.in_(goal_lesson_ids))
    rows = review_q.order_by(ReviewSchedule.next_review_date).all()
    for due, lesson_id, title in rows:
        # Overdue reviews surface TODAY, never on their original past date (JS-1): the
        # learner is not late, the review is simply what today is for.
        when = max(due, today)
        reviews_by_date.setdefault(when, []).append(ScheduleItem(
            kind=REVIEW, title=title, est_minutes=REVIEW_MINUTES,
            reason_codes=[R_REVIEW_DUE], lesson_id=str(lesson_id),
        ))

    # ── Priority 2-5: the curriculum sequence, position-anchored ─────────────────────
    sequence = _roadmap_sequence(user, goal_first)
    completed_ids = {
        str(lid) for (lid,) in db.query(LessonProgress.lesson_id)
        .filter(LessonProgress.user_id == user.id, LessonProgress.completed.is_(True))
        .all()
    }
    queue: List[ScheduleItem] = []
    for idx, task in enumerate(sequence):
        lesson_id = task.get("lesson_id") or ""
        if lesson_id and lesson_id in completed_ids:
            continue
        if lesson_id:
            codes = [R_CURRENT_LESSON if not queue else R_NEXT_IN_SEQUENCE, R_CURRENT_PATH]
            queue.append(ScheduleItem(
                kind=LESSON, title=task.get("title", "Lesson"),
                est_minutes=capacity.typical_lesson_minutes,
                reason_codes=codes, lesson_id=lesson_id,
            ))
        elif (task.get("type") or "").lower() == "checkpoint" or task.get("action"):
            queue.append(ScheduleItem(
                kind=CHECKPOINT, title=task.get("title", "Checkpoint"),
                est_minutes=capacity.typical_lesson_minutes,
                reason_codes=[R_CHECKPOINT_AFTER_LESSONS],
                task_id=str(task.get("id") or ""),
            ))

    # ── Lay the sequence onto the study dates (time changes, order never does) ───────
    days: List[ScheduleDay] = []
    cursor = 0
    for d in dates:
        day = ScheduleDay(date=d.isoformat(), is_today=(d == today))
        day.items.extend(reviews_by_date.get(d, []))          # reviews come first (D6f)
        room = max(0, per_day - len(day.items))
        for _ in range(room):
            if cursor >= len(queue):
                break
            item = queue[cursor]; cursor += 1
            if rhythm_reason not in item.reason_codes:
                item.reason_codes = item.reason_codes + [rhythm_reason]
            day.items.append(item)
        if day.items:
            days.append(day)

    return PlanProjection(
        policy_version=POLICY_VERSION, generated_at=now, horizon_days=HORIZON_DAYS,
        confidence=capacity.confidence, study_weekdays=weekdays, days=days,
        lessons_per_active_week=capacity.lessons_per_active_week,
        typical_lesson_minutes=capacity.typical_lesson_minutes,
    )
