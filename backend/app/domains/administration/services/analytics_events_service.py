# Praxis924 — canonical analytics event emitter (the single appender of analytics_events).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""`canonical-analytics-events` (OpenSpec change). `emit` is the ONLY path that appends to
`analytics_events` (a regex-scan guard test enforces this, mirroring
`test_mentor_events.py::test_only_mentor_events_appends_the_log`) — keeping the log append-only
and the emit-point auditable, same reasoning as Mentor OS's `mentor_events.py`.

**This is a SEPARATE log from Mentor OS's `learner_events`.** See
`models/analytics_event.py`'s module docstring and
`openspec/changes/canonical-analytics-events/design.md` §1 for the full "why two logs, not one"
rationale — do not add event types here that belong to Mentor-OS mentoring decisions, and do not
call `mentor_events.emit` from here or vice versa. This module knows nothing of Lucy, delivery
gating, or the Restraint mechanism — it exists purely so admin analytics (and later, a Learner
Activity / Learner Detail drill-down page) has a real, chronological event stream to read instead
of re-merging several tables ad hoc.

Emission is deliberately BEST-EFFORT everywhere it is called from: an analytics event is
re-derivable from the tables that already recorded the underlying fact (a session row, a lesson
completion, an exercise attempt, a challenge submission), so losing one to a transient DB hiccup
must never fail, roll back, or otherwise affect the learner-facing action it is attached to. Every
call site wraps `emit()` in a try/except — see the docstring at each of the five call sites for
the exact pattern this mirrors (`progress_repository.record_completion_side_effects`'s existing
Mentor OS emit call).
"""
import logging
from datetime import datetime
from typing import Iterable, Optional
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.domains.administration.models.analytics_event import AnalyticsEvent

logger = logging.getLogger("Praxis924.AnalyticsEvents")

# Event-type registry (open — new producers add here, mirroring mentor_events.py's shape).
# Five types only, each matching an existing canonical write point — no speculative types
# nothing consumes yet (design.md's Non-Goals).
SESSION_STARTED = "session_started"
SESSION_ENDED = "session_ended"
LESSON_COMPLETED = "lesson_completed"
EXERCISE_ATTEMPTED = "exercise_attempted"
CHALLENGE_SUBMITTED = "challenge_submitted"


class AnalyticsEvents:
    def emit(
        self, db: Session, *, user_id: UUID, event_type: str,
        lesson_id: Optional[UUID] = None, exercise_id: Optional[UUID] = None,
        payload: Optional[dict] = None, occurred_at: Optional[datetime] = None,
    ) -> Optional[AnalyticsEvent]:
        """Append one row. Returns None (never raises) on failure — callers must not depend on
        the return value for control flow; it exists for tests and for callers that want to log
        the created id."""
        try:
            event = AnalyticsEvent(
                user_id=user_id, event_type=event_type, lesson_id=lesson_id,
                exercise_id=exercise_id, payload=payload,
            )
            if occurred_at is not None:
                event.occurred_at = occurred_at
            db.add(event)
            db.commit()
            db.refresh(event)
            return event
        except Exception:  # noqa: BLE001 - the underlying action matters more than this log
            logger.exception(
                "analytics event emit failed: type=%s user=%s", event_type, user_id,
            )
            db.rollback()
            return None

    def count_distinct_users(self, db: Session, *, event_types: Iterable[str], since: datetime) -> int:
        """How many DISTINCT learners produced any of `event_types` since `since` — the
        primitive behind active-learner/DAU/WAU counting."""
        return (
            db.query(func.count(func.distinct(AnalyticsEvent.user_id)))
            .filter(AnalyticsEvent.event_type.in_(list(event_types)), AnalyticsEvent.occurred_at >= since)
            .scalar()
        ) or 0

    def count_events(self, db: Session, *, event_types: Iterable[str], since: datetime) -> int:
        """Total ROW count (not distinct users) for `event_types` since `since`."""
        return (
            db.query(func.count(AnalyticsEvent.id))
            .filter(AnalyticsEvent.event_type.in_(list(event_types)), AnalyticsEvent.occurred_at >= since)
            .scalar()
        ) or 0


analytics_events = AnalyticsEvents()
