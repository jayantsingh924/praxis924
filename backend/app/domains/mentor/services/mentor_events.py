# Praxis924 — Mentor OS event emitter (the single appender of learner_events).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""ADR 0020: Mentor OS *emits* events; the Lucy delivery layer consumes them. `emit` is the
ONLY path that appends to `learner_events` (a regex/AST test guards it) — keeping the log
append-only and the emit-point auditable. This module is UI-agnostic: it knows nothing of
channels, notifications, email, or the frontend (invariant L7).

Event types are string constants (an open registry). `mode`: 'ambient' (free presence) or
'push' (must clear the Restraint gate before the delivery layer sends it).
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.domains.mentor.models.learner_event import LearnerEvent

# Event-type registry (open — new producers add here).
DAILY_PLAN_GENERATED = "daily_plan_generated"     # ambient
MASTERY_MILESTONE = "mastery_milestone"           # ambient/push
REVISION_DUE = "revision_due"                      # push (Phase B)
INACTIVITY_DETECTED = "inactivity_detected"        # push (Phase B)
GOAL_ACHIEVED = "goal_achieved"                    # push (Phase B)
WEEKLY_SUMMARY = "weekly_summary"                  # push (Phase B)
RISK_DETECTED = "risk_detected"                    # push (Phase C)

# Mission Composer (LJX Phase A, slice A1): the learner declined a mission item today.
# A skip is a SIGNAL, never an error (ADR 0025 P1/D3) — read back at compose time to
# mark the item skipped for the rest of the UTC day.
MISSION_ITEM_SKIPPED = "mission_item_skipped"      # ambient

# Contextual event types (mode='contextual' — action-triggered, in-context, no gate).
LESSON_COMPLETED = "lesson_completed"
ASSESSMENT_FAILED = "assessment_failed"
RETURNED_AFTER_GAP = "returned_after_gap"
MILESTONE_REACHED = "milestone_reached"

# Modes (ADR 0020): ambient + contextual are presence (free); push is Restraint-gated.
AMBIENT = "ambient"
CONTEXTUAL = "contextual"
PUSH = "push"


class MentorEvents:
    def emit(
        self, db: Session, *, user_id: UUID, event_type: str, mode: str = PUSH,
        skill_id: Optional[UUID] = None, lesson_id: Optional[UUID] = None,
        payload: Optional[dict] = None, engine_version: Optional[str] = None,
        occurred_at: Optional[datetime] = None,
    ) -> LearnerEvent:
        """Append one event to the Observe log. The single writer (append-only).

        `occurred_at` is for MIGRATIONS ONLY (backfill_completion_side_effects, owner
        ruling 2026-08-05): recreating a derived event for a completion that really
        happened at `completed_at` must carry that real timestamp — stamping "now" onto
        yesterday's completion fabricates history (Article V). Live emitters must keep
        omitting it; the single-writer guard test is what forces even migrations to come
        through here instead of constructing rows themselves."""
        ev = LearnerEvent(
            user_id=user_id, event_type=event_type, mode=mode,
            skill_id=skill_id, lesson_id=lesson_id, payload=payload, engine_version=engine_version,
            **({"occurred_at": occurred_at} if occurred_at is not None else {}),
        )
        db.add(ev)
        db.commit()
        db.refresh(ev)
        return ev

    def recent(self, db: Session, user_id: UUID, *, event_type: Optional[str] = None, limit: int = 50) -> List[LearnerEvent]:
        """Read a learner's events (newest first) — the consume side. Read-only."""
        q = db.query(LearnerEvent).filter(LearnerEvent.user_id == user_id)
        if event_type is not None:
            q = q.filter(LearnerEvent.event_type == event_type)
        return q.order_by(LearnerEvent.occurred_at.desc()).limit(limit).all()


mentor_events = MentorEvents()
