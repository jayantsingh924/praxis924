# Praxis924 — canonical learner report schema (admin dashboard + PDF export).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# See openspec/changes/learner-report-card-v2/design.md for the full rationale.
# Four concepts that used to collide under overlapping "active" language get
# their own nested section here, on purpose, so the TYPE itself prevents one
# from silently standing in for another:
#   - `account`     — the is_active enable/disable flag (rarely changes)
#   - `presence`    — is the learner online RIGHT NOW
#   - `engagement`  — the risk grade/score (completion/accuracy/recency/streak)
#   - `recent_activity` — split into LEARNING events vs ACCOUNT events; never
#     merge a login into a "last active" figure that also claims to describe
#     learning progress, or a login-only learner reads as self-contradictory.

from datetime import datetime
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, computed_field

from app.domains.administration.schemas.active_learners import CurrentLesson


class LearnerInfo(BaseModel):
    id: UUID
    full_name: str
    email: str
    role: Literal["user", "admin"]
    avatar_url: Optional[str] = None
    joined_at: datetime


class AccountStatus(BaseModel):
    status: Literal["active", "deactivated"]


class Presence(BaseModel):
    is_online: bool


class Engagement(BaseModel):
    grade: Literal["NEW", "S", "A", "B", "C", "D"]
    # None for grades NEW/S — there isn't yet enough history to score, and a
    # fabricated 0 would read as a real (bad) score rather than "not scored".
    score: Optional[int] = None
    headline: str
    verdict: str


class LearningProgress(BaseModel):
    lessons_completed: int
    lessons_total: int
    completion_pct: int
    # A learner who has never completed a lesson AND never attempted an
    # exercise is a factually different case ("hasn't started") from one with
    # some real progress, however small — regardless of login count or
    # engagement score. Set explicitly by learner_report_service.py (which
    # sees both `lessons_completed` and Practice.exercises_attempted); NOT a
    # computed_field here because it depends on a sibling section. The PDF/
    # dashboard branch on this field, they never re-derive the distinction —
    # see design.md's "renderer never invents interpretation" rule.
    status: Literal["not_started", "in_progress"]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def lessons_remaining(self) -> int:
        return max(0, self.lessons_total - self.lessons_completed)


class Practice(BaseModel):
    exercises_attempted: int
    exercises_correct: int
    accuracy_pct: int


class Consistency(BaseModel):
    streak_days: int
    active_days: int


class Sessions(BaseModel):
    login_count: int
    # None (not 0) when login_count == 0 — the schema itself encodes "not
    # tracked" vs. "a real, measured zero" so no consumer has to guess from a
    # bare `0s`.
    total_time_seconds: Optional[int] = None
    avg_session_seconds: Optional[int] = None
    last_login_at: Optional[datetime] = None


class ActivityEvent(BaseModel):
    type: str
    label: str
    at: datetime


class RecentActivity(BaseModel):
    # Always a list — [] (never null) when there is no history for that class
    # of activity, so a consumer has exactly one branch to render ("length 0"),
    # not a null-vs-empty distinction to also handle.
    learning: List[ActivityEvent] = []
    account: List[ActivityEvent] = []


class TopLesson(BaseModel):
    lesson_id: str
    title: str
    total_seconds: int
    last_viewed_at: datetime


class Recommendation(BaseModel):
    # `encourage_start` — factually "hasn't started" (learning_progress.status
    # == "not_started"), never framed as risk; `re_engage` — was progressing,
    # has since gone quiet (engagement.grade == "D"); `none` — neither applies.
    action: Literal["encourage_start", "re_engage", "none"]
    reason: Optional[str] = None


class LearnerReport(BaseModel):
    learner: LearnerInfo
    account: AccountStatus
    presence: Presence
    engagement: Engagement
    learning_progress: LearningProgress
    practice: Practice
    consistency: Consistency
    sessions: Sessions
    recent_activity: RecentActivity
    top_lessons: List[TopLesson] = []
    recommendation: Recommendation
    # admin-active-learners-drilldown: the SAME shared signal
    # (analytics_metrics_service.current_lesson_for_users) the active-learners
    # list uses — never a second, independently-computed "what are they working
    # on" for this page. None when the learner has no in-progress, time-tracked
    # lesson (explicit absence, not a guess).
    current_lesson: Optional[CurrentLesson] = None
