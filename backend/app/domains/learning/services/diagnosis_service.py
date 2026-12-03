# Praxis924 — Mentor OS Diagnosis Engine (Spec 4). Deterministic, read-only.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Article III, part 1. Turns a weak skill (a "Learning Opportunity") into a *diagnosis*
of WHY it's weak (D13: diagnosis, not the "weak" label) — the cause names the action
(Spec 5 maps it). Deterministic, engine-side, no LLM (D12); reads only (INV-27).

The load-bearing move is **prerequisite-first** (D13 ⭐): if a prerequisite is not solid,
that is the diagnosis, pointing at the *deepest* unmet prerequisite — the one action a
generic chatbot cannot produce, because it has no prerequisite graph. Returns exactly one
**primary** diagnosis (+ optional supporting), so the Planner gets a focused input (INV-29).
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.domains.learning.repositories.skill_repository import skill_repository
from app.domains.learning.repositories.mastery_repository import mastery_repository
from app.domains.learning.services import assertion_service as asrt

# Diagnosis registry — extensible (P3): new types (motivation, burnout, …) add here
# without touching callers or the schema.
NEVER_ATTEMPTED = "never_attempted"
WEAK_PREREQUISITE = "weak_prerequisite"
DECAYING = "decaying"
LOOKS_MEMORIZED = "looks_memorized"
LOW_MASTERY_LOW_VOLUME = "low_mastery_low_volume"
ON_TRACK = "on_track"
# REPEATED_MISTAKE = "repeated_mistake"  # registered; Phase B (needs an error-pattern signal)

_MET_STATES = (asrt.DEVELOPING, asrt.STRONG)   # a prerequisite is "met" at ≥ developing
DECAY_R_THRESHOLD = 0.7


@dataclass
class Diagnosis:
    skill_id: UUID
    primary_type: str
    reason: str
    prerequisite_target: Optional[UUID] = None   # for WEAK_PREREQUISITE: the deepest unmet node
    supporting: List[str] = field(default_factory=list)


class DiagnosisService:
    def _deepest_unmet_prerequisite(
        self, db: Session, user_id: UUID, skill_id: UUID, now: datetime, seen: set,
    ) -> Optional[UUID]:
        """The deepest prerequisite of `skill_id` that is unmet (< developing) AND whose own
        prerequisites are all met — i.e. the bottom of the broken chain, fixed first."""
        for p in skill_repository.get_prerequisites(db, skill_id):
            if p.id in seen:
                continue
            seen.add(p.id)
            deeper = self._deepest_unmet_prerequisite(db, user_id, p.id, now, seen)
            if deeper is not None:
                return deeper
            view = mastery_repository.get_state_view(db, user_id, p.id, now)
            if view.state not in _MET_STATES:
                return p.id
        return None

    def diagnose(self, db: Session, user_id: UUID, skill_id: UUID, now: datetime) -> Diagnosis:
        # 1. Prerequisite-first (the ⭐ moat) — fix the deepest unmet base before the symptom.
        deepest = self._deepest_unmet_prerequisite(db, user_id, skill_id, now, set())
        if deepest is not None:
            return Diagnosis(
                skill_id, WEAK_PREREQUISITE,
                reason="A prerequisite isn't solid yet — strengthen it first.",
                prerequisite_target=deepest,
            )

        # 2. The skill's own evidence.
        v = mastery_repository.get_state_view(db, user_id, skill_id, now)
        if not v.exists or v.attempts == 0:
            return Diagnosis(skill_id, NEVER_ATTEMPTED, reason="Not started yet.")
        if v.p_known >= 0.6 and v.retrievability < DECAY_R_THRESHOLD:
            return Diagnosis(skill_id, DECAYING, reason="Was learned but is fading — a short review restores it.")
        if v.state == asrt.WEAK and v.effective_mastery >= 0.6 and v.first_try_rate < 0.5:
            return Diagnosis(
                skill_id, LOOKS_MEMORIZED,
                reason="Performance is improving, but the evidence suggests recall more than durable understanding.",
            )
        if v.state == asrt.WEAK:
            return Diagnosis(skill_id, LOW_MASTERY_LOW_VOLUME, reason="Needs more practice to build mastery.")
        return Diagnosis(skill_id, ON_TRACK, reason="On track.")


diagnosis_service = DiagnosisService()
