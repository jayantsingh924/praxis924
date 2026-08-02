# Praxis924 — Onboarding State contract pins (contract 2026-08-02 §3, §5).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
"""These pin the contract, not the implementation.

The state is DERIVED, so the tests set facts and assert the state — never the reverse. If
a future change makes them need a stored step number, that change has reintroduced the
second source of truth the contract exists to prevent.
"""
import json

import pytest

from app.models.user import User
from app.services import onboarding_state as ob


def _learner(**facts) -> User:
    """A User with only the facts under test. Not persisted — `derive` reads attributes."""
    u = User(
        email="x@example.com", password_hash="x", full_name="X",
        experience_level=facts.pop("experience_level", None),
        target_role="Dev",
    )
    for k, v in facts.items():
        setattr(u, k, v)
    return u


def test_a_fresh_learner_has_not_started(db_session):
    u = _learner()
    assert ob.derive(db_session, u)["state"] == ob.NOT_STARTED


def test_one_answer_is_in_progress_not_nothing(db_session):
    """The whole point of R2: a learner who chose a goal and left has TOLD us something.
    `not_started` would be the product forgetting a decision they made."""
    got = ob.derive(db_session, _learner(goal="interview_prep"))
    assert got["state"] == ob.IN_PROGRESS
    assert got["collected"] == ["goal"]
    assert "learning_track" in got["missing"]


def test_all_facts_but_no_roadmap_is_awaiting_roadmap_never_ready(db_session):
    """R3 — never celebrate unverified work. Every answer is in, and the product still
    may not say "you're all set", because the thing it promised does not exist yet."""
    u = _learner(goal="interview_prep", learning_track="python",
                 experience_level="fresher", weekly_commitment="4_6_hrs")
    assert ob.derive(db_session, u)["state"] == ob.AWAITING_ROADMAP


def test_ready_requires_a_real_roadmap(db_session):
    u = _learner(goal="interview_prep", learning_track="python",
                 experience_level="fresher", weekly_commitment="4_6_hrs")
    u.roadmap_data = json.dumps([{"week": 1, "tasks": []}])
    assert ob.derive(db_session, u)["state"] == ob.READY


@pytest.mark.parametrize("roadmap", ["", "   ", "null", "[]", "{}", "not json at all"])
def test_a_half_failed_roadmap_is_not_a_roadmap(db_session, roadmap):
    """REGRESSION for the honest-completion rule. Generation can leave the column set but
    meaningless — empty list, literal null, unparseable junk — and each of those reaching
    `ready` would let the celebration fire over nothing. `onboarding_completed` is a claim;
    this checks the artifact."""
    u = _learner(goal="interview_prep", learning_track="python",
                 experience_level="fresher", weekly_commitment="4_6_hrs")
    u.roadmap_data = roadmap
    assert ob.derive(db_session, u)["state"] == ob.AWAITING_ROADMAP


def test_onboarding_completed_flag_cannot_manufacture_ready(db_session):
    """The flag is client-settable. It must not be able to buy a celebration."""
    u = _learner(goal="interview_prep", learning_track="python",
                 experience_level="fresher", weekly_commitment="4_6_hrs")
    u.onboarding_completed = True
    assert ob.derive(db_session, u)["state"] == ob.AWAITING_ROADMAP


def test_weekly_commitment_is_required_and_weeks_is_not_consulted(db_session):
    """R5 + owner ruling Q1. The legacy weeks value must not stand in for the band — that
    substitution is how a silent default becomes an answer again."""
    u = _learner(goal="interview_prep", learning_track="python", experience_level="fresher")
    u.target_timeline_weeks = 4
    got = ob.derive(db_session, u)
    assert got["state"] == ob.IN_PROGRESS
    assert got["missing"] == ["weekly_commitment"]


def test_the_required_set_and_states_stay_closed():
    """Adding a required fact changes when onboarding is finished for every learner, and
    adding a state changes what surfaces must handle. Both are contract amendments."""
    assert ob.REQUIRED_FACTS == ("goal", "learning_track", "experience_level", "weekly_commitment")
    assert ob.STATES == ("not_started", "in_progress", "awaiting_roadmap", "ready")
    assert ob.COMMITMENT_BANDS == ("2_3_hrs", "4_6_hrs", "7_10_hrs", "10_plus_hrs")
