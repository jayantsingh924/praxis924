# Praxis924 — Lucy delivery layer: ambient/contextual presence + continuity (ADR 0020).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
"""The Lucy side of ADR 0020 — the *default* mode: **presence, not interruption**, and it is
**longitudinal, not session-based.** Lucy assembles what the learner sees (dashboard card,
learning companion, progress insights) from Mentor OS *outputs* — the daily plan, skill
state, and the append-only event log. It computes **no** intelligence (D34 / L1).

Continuity ("yesterday we planned X; you're halfway", "you hit a milestone") is **derived
from Mentor OS's longitudinal record**, never a Lucy-side memory store — upholding north-star
#1 (one learner model, no parallel store). "Lucy remembers" = "Lucy reads the spine and
narrates the story." Ambient presence is free (no gate); when there's nothing yet, Lucy is
honestly **warming up** (D8), never faking.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.challenge import LessonChallenge
from app.models.learner_daily_plan import LearnerDailyPlan
from app.models.content import ContentItem, ContentStatus
from app.models.skill import ContentItemSkill
from app.repositories.mastery_repository import mastery_repository
from app.services.planner_service import planner_service
from app.services import mentor_events
from app.services import assertion_service as asrt

DASHBOARD, LEARN, PROGRESS = "dashboard", "learn", "progress"
_PROGRESSED = (asrt.DEVELOPING, asrt.STRONG)


@dataclass
class PresenceItem:
    skill_id: str
    skill_name: str
    kind: str
    reason: str
    est_minutes: int
    lesson_id: str = ""      # a lesson that teaches this skill — the "act on it" link (may be "")
    lesson_title: str = ""
    # A practice challenge for this skill — "Recommended today" can point at practice, not
    # just reading. Empty when no published+generated challenge exists (degrade, never
    # dead-link — D22 spirit); the lesson link above is unaffected either way.
    challenge_id: str = ""
    challenge_title: str = ""
    challenge_lesson_id: str = ""   # the lesson the challenge belongs to (the practice route needs it)


@dataclass
class ContinuityNote:
    """A thread of the ongoing relationship, derived from the longitudinal record.
    `text_seed` is deterministic; the LLM prose layer phrases it naturally later."""
    kind: str        # 'plan_followup' | 'milestone'
    text_seed: str


@dataclass
class MentorPresence:
    surface: str
    lead: str            # the one facet Lucy surfaces now: warming_up|celebration|focus|warning|recap
    warming_up: bool
    greeting_seed: str
    today_focus: List[PresenceItem] = field(default_factory=list)
    est_minutes: int = 0
    encouragement: str = ""
    continuity: List[ContinuityNote] = field(default_factory=list)   # the "we've been here before" thread


class MentorDelivery:
    def get_continuity(self, db: Session, user_id: UUID, now: datetime) -> List[ContinuityNote]:
        """Narrate the evolving story from Mentor OS's longitudinal record — NOT a Lucy store."""
        notes: List[ContinuityNote] = []

        # Yesterday's plan → how far the learner has moved on it (read plan history + today's state).
        yesterday = now.date() - timedelta(days=1)
        yplan = (
            db.query(LearnerDailyPlan)
            .filter(LearnerDailyPlan.user_id == user_id, LearnerDailyPlan.plan_date == yesterday)
            .first()
        )
        if yplan and yplan.items:
            total = len(yplan.items)
            progressed = sum(
                1 for it in yplan.items
                if mastery_repository.get_state_view(db, user_id, UUID(it["skill_id"]), now).state in _PROGRESSED
            )
            noun = "focus item" if total == 1 else "focus items"
            if progressed == 0:
                text = f"Yesterday's plan had {total} {noun} — let's keep that momentum going today."
            elif progressed == total:
                text = f"Yesterday we planned {total} {noun}, and you've moved every one forward — strong work."
            else:
                text = f"Yesterday we planned {total} {noun}; you've moved {progressed} forward already."
            notes.append(ContinuityNote("plan_followup", text))

        # A recent milestone → celebrate the achievement (from the event log). MASTERY_MILESTONE
        # (mastery_repository) is the only producer that exists today. MILESTONE_REACHED is
        # reserved for a broader future milestone (e.g. framework/path completion, Phase B) with
        # no producer yet — querying it here would be a permanently-empty DB call on every
        # presence fetch (this endpoint's hot path). Re-add it to this OR-chain once a real
        # emitter lands; do not query an event type nothing emits.
        milestones = mentor_events.mentor_events.recent(
            db, user_id, event_type=mentor_events.MASTERY_MILESTONE, limit=1
        )
        if milestones:
            notes.append(ContinuityNote("milestone", "You just reached a mastery milestone — nice work."))

        return notes

    def _attach_lessons(self, db: Session, focus: List[PresenceItem]) -> None:
        """Make each focus item actionable: resolve a PUBLISHED lesson that teaches its skill (one
        batched query, not N+1), so the learner can open it and practice. A skill with no eligible
        lesson tagged yet leaves the link empty — the card degrades to text, never a dead link
        (D22 spirit). `status == published` mirrors the gate every learner-facing lesson route
        already enforces (`api/v1/content.py`) — tagging is admin-driven and can happen before
        publish, so this must not surface a draft lesson id to a learner."""
        if not focus:
            return
        skill_ids = {UUID(i.skill_id) for i in focus}
        rows = (
            db.query(ContentItemSkill.skill_id, ContentItem.id, ContentItem.title)
            .join(ContentItem, ContentItem.id == ContentItemSkill.content_item_id)
            .filter(ContentItemSkill.skill_id.in_(skill_ids), ContentItem.status == ContentStatus.published)
            .order_by(ContentItem.title)   # deterministic pick when several lessons teach a skill
            .all()
        )
        lesson_by_skill: dict = {}
        for sk_id, lid, title in rows:
            lesson_by_skill.setdefault(sk_id, (str(lid), title))
        for i in focus:
            hit = lesson_by_skill.get(UUID(i.skill_id))
            if hit:
                i.lesson_id, i.lesson_title = hit

    def _attach_challenges(self, db: Session, focus: List[PresenceItem]) -> None:
        """Optionally attach one practice challenge per focus skill (one batched query, like
        `_attach_lessons` — no N+1). Two non-negotiable filters: the challenge's lesson must
        be PUBLISHED (mirrors the draft-leak gate in `_attach_lessons`), and the challenge
        must already be GENERATED — an ungenerated one triggers first-open generation, which
        503s when the provider is down; recommending "practice this today" and handing the
        learner a 503 is worse than recommending nothing. A skill with no eligible challenge
        leaves the reference empty and the card degrades to its lesson link (D22 spirit)."""
        if not focus:
            return
        skill_ids = {UUID(i.skill_id) for i in focus}
        rows = (
            db.query(LessonChallenge.skill_id, LessonChallenge.id, LessonChallenge.title, LessonChallenge.lesson_id)
            .join(ContentItem, ContentItem.id == LessonChallenge.lesson_id)
            .filter(
                LessonChallenge.skill_id.in_(skill_ids),
                LessonChallenge.is_generated.is_(True),
                ContentItem.status == ContentStatus.published,
            )
            # Deterministic pick when several challenges match a skill.
            .order_by(LessonChallenge.title, LessonChallenge.order_index, LessonChallenge.id)
            .all()
        )
        challenge_by_skill: dict = {}
        for sk_id, cid, title, lid in rows:
            challenge_by_skill.setdefault(sk_id, (str(cid), title, str(lid)))
        for i in focus:
            hit = challenge_by_skill.get(UUID(i.skill_id))
            if hit:
                i.challenge_id, i.challenge_title, i.challenge_lesson_id = hit

    def get_presence(self, db: Session, user_id: UUID, surface: str, now: datetime) -> MentorPresence:
        """Assemble the ambient presence for a surface — today's focus + the ongoing story."""
        plan = planner_service.get_or_build_plan(db, user_id, now)
        continuity = self.get_continuity(db, user_id, now)

        if not plan.items:
            # Cold-start / dormant: honest warming-up (D8) — but continuity (a past milestone,
            # yesterday's thread) can still make Lucy feel present even with no plan today.
            return MentorPresence(
                surface=surface, lead="warming_up", warming_up=True,
                greeting_seed="I'm still learning how you learn — do a few lessons and I'll start guiding you.",
                continuity=continuity,
            )

        focus = [
            PresenceItem(
                skill_id=i["skill_id"], skill_name=i.get("skill_name", ""),
                kind=i["kind"], reason=i["reason"], est_minutes=i["est_minutes"],
            )
            for i in plan.items
        ]
        self._attach_lessons(db, focus)
        self._attach_challenges(db, focus)
        # The one facet Lucy leads with — a delivery decision (what to present), chosen
        # deterministically from Mentor OS state/events. A fresh milestone → celebrate; else focus.
        lead = "celebration" if any(c.kind == "milestone" for c in continuity) else "focus"
        return MentorPresence(
            surface=surface, lead=lead, warming_up=False,
            greeting_seed="Here's what will help you most today.",
            today_focus=focus,
            est_minutes=plan.est_minutes,
            encouragement=f"A focused {plan.est_minutes} minutes moves you forward.",
            continuity=continuity,
        )


mentor_delivery = MentorDelivery()
