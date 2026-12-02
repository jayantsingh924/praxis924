# Praxis924 — canonical analytics event log (AnalyticsEvent). Append-only.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The foundation for `canonical-analytics-events` (OpenSpec change): a platform-wide analytics
log, seeded going forward at existing write points (session start/end, lesson completion,
exercise attempt, challenge submission) so a future drill-down/Learner-Activity/timeline page has
a real, chronological, cross-event-type stream to read instead of re-merging several tables ad hoc.

**This is a SEPARATE table from Mentor OS's `learner_events` (`models/learner_event.py`) — do NOT
confuse or merge the two.** `learner_events` is ADR 0020's Observe log: it feeds AI-mentoring
decisions (the Lucy delivery layer, gated by Restraint), has its own single-writer invariant
(`mentor_events.emit`, guarded by `test_mentor_events.py`), and its `mode` field encodes a
delivery-gating concept (`ambient`/`push`) that has no meaning here. This table feeds admin
analytics/reporting instead — high-volume counting and aggregation across all learners, no
delivery/gating semantics. See `openspec/changes/canonical-analytics-events/design.md` §1 for the
full "why two logs, not one" rationale. Written only via `services/analytics_events_service.py`
(its own guard test: `test_analytics_events.py::test_only_analytics_events_appends_the_log`).

`lesson_id`/`exercise_id` are plain UUIDs (no FK) on purpose, matching `LearnerEvent`'s existing
pattern: an event is a historical record; a later delete of the referenced lesson/exercise must
not mutate or cascade into the event.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, DateTime, ForeignKey, Index, JSON, func
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.core.database import Base

JSONColumn = JSON().with_variant(JSONB(), "postgresql")


class AnalyticsEvent(Base):
    __tablename__ = "analytics_events"
    # Declared here too, not only in the Alembic migration — CD starts the backend
    # (create_all) BEFORE running migrations, so create_all can win the race and
    # create this table first; the migration's has_table guard then skips ALL its
    # index creation, including this composite one, if it isn't ALSO declared at the
    # model level (same "declare DB-level defaults on the model, not only in the
    # migration" trap CLAUDE.md documents for column defaults — caught here via a
    # missing index on a freshly create_all'd dev DB, 2026-08-15).
    __table_args__ = (
        Index("ix_analytics_events_user_occurred", "user_id", "occurred_at"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    event_type = Column(String(50), nullable=False, index=True)
    lesson_id = Column(UUID(as_uuid=True), nullable=True)      # no FK — event outlives the lesson
    exercise_id = Column(UUID(as_uuid=True), nullable=True)    # no FK — event outlives the exercise
    payload = Column(JSONColumn, nullable=True)
    occurred_at = Column(
        DateTime(timezone=True), nullable=False,
        default=lambda: datetime.now(timezone.utc), server_default=func.now(), index=True,
    )
