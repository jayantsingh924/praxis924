# Praxis924 — Mentor OS: the learner's observed learning capacity (ADR 0030, slice S1).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""**JS-2**: how the learner ACTUALLY studies, derived from recorded evidence.

This is Mentor OS knowledge, not a projection internal (ADR 0030 D1/D6d): the Plan
Projection and Lucy both consume it, neither computes it. Data flows one way —
evidence → this observation → {plan projection, Lucy, mission}.

**Named for what it will hold, not only what it holds today** (ADR 0030 Amendment 1).
Capacity today = pace + rhythm + real effort. Fatigue, consistency and confidence are
the expected next signals, and they belong *here* — a consumer that derives any of them
itself is the second brain D1 forbids.

Owner lock-ins encoded here:

- **Window = 30 days, recency-weighted** (last 7 days heaviest). Fourteen days is too
  reactive: one vacation, festival or release week destroys the pattern.
- **Confidence gate = ≥3 active weeks AND ≥6 completed lessons.** Two weeks is still the
  experimenting phase. Below the gate we say `warming_up` and the caller must fall back
  to the learner's stated preference — *strong claims require strong evidence*.
- **No lateness anywhere.** This module reports rhythm and pace; it never computes
  "behind", "missed" or a deadline (D3/JS-1). A quiet learner simply has less evidence.

Everything is DERIVED ON READ. Nothing here is stored.
"""
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from statistics import median
from typing import Dict, List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.domains.community.models.activity import LessonTimeSpent
from app.domains.learning.models.progress import ExerciseAttempt, LessonProgress

POLICY_VERSION = "learning-capacity-v1"

WINDOW_DAYS = 30            # owner lock-in
RECENT_DAYS = 7             # the heavily-weighted tail
RECENT_WEIGHT = 2.0         # last 7 days count double when weighting rhythm
OLDER_WEIGHT = 1.0

MIN_ACTIVE_WEEKS = 3        # owner lock-in: confidence gate
MIN_COMPLETIONS = 6         # owner lock-in

# A study day must clear this to count as real study, not an accidental page-open.
MIN_ACTIVE_SECONDS = 60

WARMING_UP, CONFIDENT = "warming_up", "confident"

# Fallback effort when a lesson has never been timed by anyone (minutes).
DEFAULT_LESSON_MINUTES = 20
# Sanity clamps: a browser tab left open overnight is not a 9-hour lesson.
MIN_LESSON_MINUTES, MAX_LESSON_MINUTES = 3, 90


@dataclass
class LearningCapacity:
    """Observed capacity to learn. `confidence == warming_up` ⇒ callers MUST fall back
    to the learner's stated preference; the numbers here are then informational only."""
    policy_version: str
    confidence: str                       # warming_up | confident
    active_weeks: int                     # distinct ISO weeks with real study in-window
    completions: int                      # lessons completed in-window
    lessons_per_active_week: float        # pace over weeks the learner actually showed up
    study_weekdays: List[int] = field(default_factory=list)   # 0=Mon … 6=Sun, weighted
    typical_lesson_minutes: int = DEFAULT_LESSON_MINUTES
    # Structured reasons for JS-4 — Lucy phrases these, never invents her own.
    reason_codes: List[str] = field(default_factory=list)

    @property
    def is_confident(self) -> bool:
        return self.confidence == CONFIDENT


def _aware(dt: Optional[datetime]) -> Optional[datetime]:
    """DB datetimes read back naive on SQLite despite DateTime(timezone=True)."""
    if dt is not None and dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _study_days(db: Session, user_id: UUID, since: datetime, now: Optional[datetime] = None) -> Dict[date, float]:
    """UTC day → weight, for days with REAL study evidence in the window.

    Three independent signals, because any one alone lies: completions (finished work),
    attempts (practice that may not have finished a lesson), and time-on-lesson (reading
    that produced neither yet). A day counts once regardless of how many signals fired —
    this measures *whether* the learner showed up, not how much they did.
    """
    days: Dict[date, float] = {}

    def _mark(dt: Optional[datetime]) -> None:
        d = _aware(dt)
        if d is None or d < since:
            return
        days.setdefault(d.date(), 0.0)

    for (completed_at,) in (
        db.query(LessonProgress.completed_at)
        .filter(LessonProgress.user_id == user_id,
                LessonProgress.completed.is_(True),
                LessonProgress.completed_at.isnot(None))
        .all()
    ):
        _mark(completed_at)

    for (created_at,) in (
        db.query(ExerciseAttempt.created_at)
        .filter(ExerciseAttempt.user_id == user_id, ExerciseAttempt.studied())
        .all()
    ):
        _mark(created_at)

    for last_seen, seconds in (
        db.query(LessonTimeSpent.last_heartbeat_at, LessonTimeSpent.total_seconds)
        .filter(LessonTimeSpent.user_id == user_id)
        .all()
    ):
        if (seconds or 0) >= MIN_ACTIVE_SECONDS:
            _mark(last_seen)

    # Recency weighting (owner lock-in): the last 7 days speak loudest, but the older
    # 23 keep a single unusual week from redefining the learner's rhythm.
    ref_time = now or datetime.now(timezone.utc)
    recent_cutoff = (ref_time - timedelta(days=RECENT_DAYS)).date()
    for d in days:
        days[d] = RECENT_WEIGHT if d >= recent_cutoff else OLDER_WEIGHT
    return days


def _typical_minutes(db: Session, user_id: UUID) -> int:
    """Median-ish real effort per lesson from measured time, clamped for sanity.

    Median rather than mean: one abandoned tab would drag a mean into nonsense, and the
    estimate is shown to the learner as a planning aid (D5)."""
    rows = [
        s for (s,) in db.query(LessonTimeSpent.total_seconds)
        .filter(LessonTimeSpent.user_id == user_id)
        .all() if s and s >= MIN_ACTIVE_SECONDS
    ]
    if not rows:
        return DEFAULT_LESSON_MINUTES
    # True median (statistics.median averages the two middles on an even count). Picking
    # the upper-middle instead would drift toward the outlier on small samples — the one
    # thing the median is here to resist.
    minutes = round(median(rows) / 60)
    return max(MIN_LESSON_MINUTES, min(MAX_LESSON_MINUTES, minutes))


def observe(db: Session, user_id: UUID, now: Optional[datetime] = None) -> LearningCapacity:
    """Derive the learner's observed capacity — pace, rhythm, effort. Never stored."""
    now = now or datetime.now(timezone.utc)
    since = now - timedelta(days=WINDOW_DAYS)

    day_weights = _study_days(db, user_id, since, now)
    completions = (
        db.query(LessonProgress.id)
        .filter(LessonProgress.user_id == user_id,
                LessonProgress.completed.is_(True),
                LessonProgress.completed_at.isnot(None),
                LessonProgress.completed_at >= since)
        .count()
    )

    active_weeks = len({d.isocalendar()[:2] for d in day_weights})
    per_week = round(completions / active_weeks, 2) if active_weeks else 0.0

    # Weighted weekday rhythm: which days does this learner actually show up on?
    weekday_score: Dict[int, float] = defaultdict(float)
    for d, w in day_weights.items():
        weekday_score[d.weekday()] += w
    # Keep weekdays carrying at least a third of the strongest day's weight — a single
    # stray Tuesday must not join a weekend rhythm.
    study_weekdays: List[int] = []
    if weekday_score:
        top = max(weekday_score.values())
        study_weekdays = sorted(wd for wd, s in weekday_score.items() if s >= top / 3)

    confident = active_weeks >= MIN_ACTIVE_WEEKS and completions >= MIN_COMPLETIONS

    # JS-4: structured reasons only — Lucy phrases them (ADR 0026).
    reasons: List[str] = []
    if confident:
        reasons.append("OBSERVED_RHYTHM")
        if per_week >= 4:
            reasons.append("PACE_FAST")
        elif per_week and per_week <= 1:
            reasons.append("PACE_GENTLE")
    else:
        reasons.append("WARMING_UP")

    return LearningCapacity(
        policy_version=POLICY_VERSION,
        confidence=CONFIDENT if confident else WARMING_UP,
        active_weeks=active_weeks,
        completions=completions,
        lessons_per_active_week=per_week,
        study_weekdays=study_weekdays,
        typical_lesson_minutes=_typical_minutes(db, user_id),
        reason_codes=reasons,
    )
