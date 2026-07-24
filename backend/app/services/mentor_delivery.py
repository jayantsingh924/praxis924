# Praxis924 — Lucy delivery layer: ambient/contextual presence (ADR 0020).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
"""The Lucy side of ADR 0020 — the *default* mode: **presence, not interruption.** Lucy
assembles what the learner sees (dashboard card, learning companion, progress insights)
from Mentor OS *outputs* (the daily plan, skill state, events). It computes **no**
intelligence (D34 / L1): the facts and reasons come from Mentor OS; Lucy arranges and
(later, via the LLM prose layer) phrases them.

Ambient presence is **free** — no Restraint gate (the learner is here, not being
interrupted). When there is nothing to say (no plan yet), Lucy is honestly **warming up**
— never faking intelligence (D8, the cold-start decision). The proactive *push* path
(Restraint-gated) is a separate module.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.services.planner_service import planner_service

DASHBOARD, LEARN, PROGRESS = "dashboard", "learn", "progress"


@dataclass
class PresenceItem:
    skill_id: str
    kind: str
    reason: str
    est_minutes: int


@dataclass
class MentorPresence:
    """The ambient card content for one surface. `warming_up` = honest cold-start (no data
    yet). `greeting_seed`/`encouragement` are deterministic seeds the LLM prose layer phrases
    later; `today_focus` carries the engine's plan items verbatim (facts, D34)."""
    surface: str
    warming_up: bool
    greeting_seed: str
    today_focus: List[PresenceItem] = field(default_factory=list)
    est_minutes: int = 0
    encouragement: str = ""


class MentorDelivery:
    def get_presence(self, db: Session, user_id: UUID, surface: str, now: datetime) -> MentorPresence:
        """Assemble the ambient presence for a surface from Mentor OS outputs. Triggers the
        lazy daily-plan generation (Spec 5) — reading it is what makes today's plan exist."""
        plan = planner_service.get_or_build_plan(db, user_id, now)

        if not plan.items:
            # Cold-start / dormant: honest warming-up. Never fabricate guidance (D8).
            return MentorPresence(
                surface=surface, warming_up=True,
                greeting_seed="I'm still learning how you learn — do a few lessons and I'll start guiding you.",
            )

        focus = [
            PresenceItem(skill_id=i["skill_id"], kind=i["kind"], reason=i["reason"], est_minutes=i["est_minutes"])
            for i in plan.items
        ]
        return MentorPresence(
            surface=surface, warming_up=False,
            greeting_seed="Here's what will help you most today.",
            today_focus=focus,
            est_minutes=plan.est_minutes,
            encouragement=f"A focused {plan.est_minutes} minutes moves you forward.",
        )


mentor_delivery = MentorDelivery()
