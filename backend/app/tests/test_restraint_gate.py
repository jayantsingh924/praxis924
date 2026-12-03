# Praxis924 — Mentor OS Restraint Gate tests (Spec 7 / ADR 0020).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Every push is earned: silence-default, feature-flag OFF, ranking, budget, safety bypass."""
from types import SimpleNamespace

from app.domains.mentor.services import restraint_gate as gate
from app.domains.mentor.services import mentor_events as me


def _c(event_type):
    return SimpleNamespace(event_type=event_type)


def test_silence_is_the_default():
    assert gate.sanction([], enabled=True) == []


def test_flag_off_silences_everything_but_safety(db_session=None):
    cands = [_c(me.REVISION_DUE), _c(me.INACTIVITY_DETECTED), _c(me.RISK_DETECTED)]
    out = gate.sanction(cands, enabled=False)
    assert [c.event_type for c in out] == [me.RISK_DETECTED]   # only safety bypasses OFF (INV-50/51)


def test_flag_on_ranks_then_budgets():
    cands = [_c(me.WEEKLY_SUMMARY), _c(me.REVISION_DUE), _c(me.INACTIVITY_DETECTED)]
    out = gate.sanction(cands, enabled=True, budget=2, already_sent_today=0)
    assert [c.event_type for c in out] == [me.REVISION_DUE, me.INACTIVITY_DETECTED]  # priority order, capped at 2


def test_safety_critical_bypasses_budget():
    cands = [_c(me.REVISION_DUE), _c(me.RISK_DETECTED)]
    out = gate.sanction(cands, enabled=True, budget=0)   # no discretionary room …
    assert [c.event_type for c in out] == [me.RISK_DETECTED]   # … but safety still passes (INV-50)


def test_budget_respects_already_sent():
    cands = [_c(me.REVISION_DUE), _c(me.INACTIVITY_DETECTED)]
    out = gate.sanction(cands, enabled=True, budget=2, already_sent_today=1)
    assert len(out) == 1   # 1 of today's 2 already spent
