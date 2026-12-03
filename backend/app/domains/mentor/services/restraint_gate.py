# Praxis924 — Mentor OS Restraint Gate (Intervention Engine, Spec 7 / ADR 0020).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Every proactive *push* (a notification/email that interrupts the learner) must be EARNED.
Ambient presence bypasses this entirely — this gate governs only pushes.

Discipline (Article VII): **silence is the default** (D39); pushes are **feature-flagged OFF**
until their producers exist and are validated (INV-51 — we are in Phase B but no push producer
has shipped, so OFF is correct and safe); they **compete and are ranked** (D44) and drawn from a
per-day **budget** (D43); **safety-critical bypasses** the flag and the budget (INV-50 — a real
risk is never silenced). Pure decision logic — no DB, no channels (L7).
"""
from typing import List, Sequence

from app.domains.mentor.services import mentor_events

# Feature flag (INV-51). Flip ON only when a push producer is built + validated in Phase B.
PROACTIVE_ENABLED = False
DAILY_PUSH_BUDGET = 2   # discretionary pushes per learner per day (D43; tunable)

# Priority for competition (D44) — lower = higher priority.
_PRIORITY = {
    mentor_events.RISK_DETECTED: 0,          # safety-critical
    mentor_events.REVISION_DUE: 1,
    mentor_events.INACTIVITY_DETECTED: 2,
    mentor_events.GOAL_ACHIEVED: 3,
    mentor_events.WEEKLY_SUMMARY: 4,
}
_SAFETY_CRITICAL = frozenset({mentor_events.RISK_DETECTED})


def sanction(
    candidates: Sequence, *, enabled: bool = None, already_sent_today: int = 0,
    budget: int = DAILY_PUSH_BUDGET,
) -> List:
    """Given candidate push events (objects with `.event_type`), return the subset that may
    actually be pushed. Silence (empty) is the default and the common case.

    - Flag OFF ⇒ only safety-critical passes (INV-50/INV-51).
    - Flag ON ⇒ rank by priority (D44); discretionary pushes draw from the remaining daily
      budget (D43); safety-critical bypasses both flag and budget.
    """
    enabled = PROACTIVE_ENABLED if enabled is None else enabled

    if not enabled:
        return [c for c in candidates if c.event_type in _SAFETY_CRITICAL]

    ranked = sorted(candidates, key=lambda c: _PRIORITY.get(c.event_type, 99))
    sanctioned, spent = [], already_sent_today
    for c in ranked:
        if c.event_type in _SAFETY_CRITICAL:
            sanctioned.append(c)               # never budgeted away (INV-50)
        elif spent < budget:
            sanctioned.append(c)
            spent += 1
    return sanctioned
