# Praxis924 — Mentor OS Assertion Policy tests (Spec 3).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Pins Article II: state classification (incl. the memorized clause) and rung gating
(incl. INV-17 — MCQ-only can never reach Mastery; and D8 — Silent is a valid result)."""
from app.domains.learning.services import assertion_service as a


# --- state classification (Spec 3 §3) ---------------------------------------

def test_unknown_when_no_attempts():
    assert a.classify_state(effective_mastery=0.0, first_try_rate=0.0, attempts=0, certainty=0.0) == a.UNKNOWN


def test_unknown_when_certainty_low():
    assert a.classify_state(effective_mastery=0.9, first_try_rate=1.0, attempts=1, certainty=0.1) == a.UNKNOWN


def test_weak_when_low_mastery():
    assert a.classify_state(effective_mastery=0.4, first_try_rate=0.9, attempts=5, certainty=0.8) == a.WEAK


def test_weak_when_memorized_high_mastery_low_first_try():
    # The memorized clause: mastery looks fine, but first-try rate is poor ⇒ weak, not strong.
    assert a.classify_state(effective_mastery=0.85, first_try_rate=0.3, attempts=8, certainty=0.9) == a.WEAK


def test_developing_band():
    assert a.classify_state(effective_mastery=0.7, first_try_rate=0.7, attempts=6, certainty=0.8) == a.DEVELOPING


def test_strong_requires_high_mastery_and_first_try():
    assert a.classify_state(effective_mastery=0.9, first_try_rate=0.8, attempts=8, certainty=0.9) == a.STRONG


def test_high_mastery_moderate_first_try_is_developing_not_strong():
    assert a.classify_state(effective_mastery=0.9, first_try_rate=0.55, attempts=8, certainty=0.9) == a.DEVELOPING


# --- rung gating (Spec 3 §2 + D7) -------------------------------------------

def _firm_inputs(**over):
    base = dict(effective_mastery=0.9, certainty=0.8, first_try_rate=0.8,
                attempts=6, distinct_items=3, retrievability=0.9)
    base.update(over)
    return base


def test_silent_below_evidence_floor():
    assert a.classify(**_firm_inputs(attempts=2)).rung == a.SILENT       # < 3 attempts
    assert a.classify(**_firm_inputs(distinct_items=1)).rung == a.SILENT # < 2 distinct items


def test_soft_when_certainty_or_recency_short():
    assert a.classify(**_firm_inputs(certainty=0.3)).rung == a.SOFT
    assert a.classify(**_firm_inputs(retrievability=0.2)).rung == a.SOFT  # stale can't be Firm


def test_firm_when_gates_met():
    assert a.classify(**_firm_inputs()).rung == a.FIRM


def test_mcq_only_never_reaches_mastery():
    # Strong state, all gates met, but MCQ-only (has_non_mcq_evidence=False) ⇒ caps at Firm.
    res = a.classify(**_firm_inputs(has_non_mcq_evidence=False))
    assert res.rung == a.FIRM
    assert res.provisional is True


def test_mastery_reachable_with_non_mcq_and_strong():
    res = a.classify(**_firm_inputs(has_non_mcq_evidence=True))
    assert res.rung == a.MASTERY
    assert res.provisional is False
