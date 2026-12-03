# Praxis924 — Observation Engine contract tests (ADR 0024).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""These tests enforce the CONTRACT, not the implementation: the threshold gate (C8),
the evidence spine (D8 — no observation without evidence, chains down to attempt ids),
learner dismissal semantics (D5 — dismissed feeds no chain, never resurfaces), and the
dedupe/resolve lifecycle. Rules are pure functions; the write path is exercised against
the test DB with the evidence/state lookups monkeypatched, so the tests pin behaviour
without needing the full mastery pipeline fixture stack."""
import uuid
from datetime import datetime, timezone

import pytest

from app.core.config import settings
from app.domains.mentor.models.mentor_observation import MentorObservation
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.repositories.mastery_repository import StateView
from app.domains.learning.services import assertion_service as asrt
from app.domains.mentor.services import observation_engine as obs


def _view(**over):
    base = dict(
        skill_id=uuid.uuid4(), exists=True, p_known=0.5, effective_mastery=0.5,
        certainty=0.5, first_try_rate=0.5, retrievability=0.9,
        attempts=settings.OBS_MIN_EVIDENCE, distinct_items=3,
        state=asrt.DEVELOPING, rung=asrt.SOFT, provisional=False,
    )
    base.update(over)
    return StateView(**base)


# ---------------------------------------------------------------- pure rules

def test_threshold_gate_says_nothing_below_min_evidence():
    v = _view(attempts=settings.OBS_MIN_EVIDENCE - 1, state=asrt.WEAK)
    assert obs.candidate_kinds(v) == []


def test_no_state_row_produces_nothing():
    assert obs.candidate_kinds(_view(exists=False, attempts=50)) == []


def test_weak_skill_is_observed():
    assert obs.WEAK_SKILL_PERSISTENT in obs.candidate_kinds(_view(state=asrt.WEAK))


def test_decay_is_observed():
    v = _view(p_known=0.8, retrievability=0.5)
    assert obs.DECAY in obs.candidate_kinds(v)


def test_quiz_strong_code_missing_is_observed():
    v = _view(provisional=True, rung=asrt.FIRM)
    assert obs.QUIZ_STRONG_CODE_MISSING in obs.candidate_kinds(v)


def test_silent_rung_never_counts_as_quiz_strong():
    v = _view(provisional=True, rung=asrt.SILENT)
    assert obs.QUIZ_STRONG_CODE_MISSING not in obs.candidate_kinds(v)


def test_weak_provisional_skill_is_not_called_quiz_strong():
    # The contradiction the owner caught on the dashboard (2026-07-30): one card
    # claimed a skill both "keeps slipping" and "strong on quizzes". Weakness wins —
    # the code-gap kind only fires when the quiz evidence itself reads strong.
    v = _view(provisional=True, rung=asrt.FIRM, state=asrt.WEAK)
    kinds = obs.candidate_kinds(v)
    assert obs.WEAK_SKILL_PERSISTENT in kinds
    assert obs.QUIZ_STRONG_CODE_MISSING not in kinds


def test_soft_rung_is_not_quiz_strong():
    # Soft-rung quiz evidence isn't a "strong" claim (v2 tightening).
    v = _view(provisional=True, rung=asrt.SOFT)
    assert obs.QUIZ_STRONG_CODE_MISSING not in obs.candidate_kinds(v)


def test_confirmed_strength_is_observed_without_action():
    v = _view(state=asrt.STRONG, provisional=False)
    assert obs.STRONG_CONFIRMED in obs.candidate_kinds(v)
    assert obs.STRONG_CONFIRMED not in obs._ACTIONS  # a note, never a recommendation


def test_confidence_tracks_evidence_volume():
    assert obs.confidence_for(settings.OBS_HIGH_EVIDENCE - 1) == "medium"
    assert obs.confidence_for(settings.OBS_HIGH_EVIDENCE) == "high"


def test_policy_version_carries_active_thresholds():
    # OQ-1: tuned thresholds must be distinguishable in history.
    assert f"min={settings.OBS_MIN_EVIDENCE}" in obs.policy_version()
    assert f"high={settings.OBS_HIGH_EVIDENCE}" in obs.policy_version()


# ------------------------------------------------------------- write path

class _FakeSkill:
    def __init__(self, name="Input Modeling"):
        self.id = uuid.uuid4()
        self.name = name


@pytest.fixture
def learner(db_session):
    u = User(
        email=f"obs-{uuid.uuid4().hex[:8]}@test.dev", password_hash="x",
        full_name="Obs Tester", experience_level=ExperienceLevel.fresher, target_role="Dev",
    )
    db_session.add(u)
    db_session.commit()
    db_session.refresh(u)
    return u


def _wire(monkeypatch, skill, view, evidence):
    monkeypatch.setattr(obs, "_views_for_user", lambda db, uid, now: [(skill, view)])
    monkeypatch.setattr(obs, "_evidence_for_skill", lambda db, uid, sid: list(evidence))


def test_no_observation_is_written_without_evidence(db_session, learner, monkeypatch):
    """D8, the spine: a qualifying pattern with no locatable evidence refs is REFUSED."""
    _wire(monkeypatch, _FakeSkill(), _view(state=asrt.WEAK), evidence=[])
    assert obs.refresh_observations(db_session, learner.id) == 0
    assert db_session.query(MentorObservation).count() == 0


def test_observation_carries_evidence_and_policy(db_session, learner, monkeypatch):
    refs = [str(uuid.uuid4()) for _ in range(3)]
    _wire(monkeypatch, _FakeSkill(), _view(state=asrt.WEAK), evidence=refs)
    assert obs.refresh_observations(db_session, learner.id) == 1
    row = db_session.query(MentorObservation).one()
    assert row.evidence_refs == refs
    assert row.policy_version == obs.policy_version()
    assert row.confidence in ("medium", "high")
    assert row.skill_name == "Input Modeling"


def test_refresh_is_idempotent_no_duplicate_active(db_session, learner, monkeypatch):
    skill = _FakeSkill()
    _wire(monkeypatch, skill, _view(state=asrt.WEAK), evidence=[str(uuid.uuid4())])
    assert obs.refresh_observations(db_session, learner.id) == 1
    assert obs.refresh_observations(db_session, learner.id) == 0
    assert db_session.query(MentorObservation).count() == 1


def test_condition_ending_resolves_not_dismisses(db_session, learner, monkeypatch):
    skill = _FakeSkill()
    _wire(monkeypatch, skill, _view(state=asrt.WEAK), evidence=[str(uuid.uuid4())])
    obs.refresh_observations(db_session, learner.id)
    # The skill recovers: WEAK no longer holds.
    _wire(monkeypatch, skill, _view(state=asrt.DEVELOPING), evidence=[str(uuid.uuid4())])
    obs.refresh_observations(db_session, learner.id)
    row = db_session.query(MentorObservation).one()
    assert row.resolved_at is not None
    assert row.dismissed_at is None  # system resolution is NOT learner refusal


def test_recommendation_chain_traces_to_evidence(db_session, learner, monkeypatch):
    """D8 end-to-end: because → observation → attempt ids."""
    refs = [str(uuid.uuid4()), str(uuid.uuid4())]
    _wire(monkeypatch, _FakeSkill("Terminal"), _view(state=asrt.WEAK), evidence=refs)
    recs = obs.recommendations(db_session, learner.id)
    assert len(recs) == 1
    assert recs[0].action == "practice_skill"
    assert recs[0].skill_name == "Terminal"
    assert recs[0].because[0].evidence_refs == refs
    row = db_session.query(MentorObservation).one()
    assert recs[0].because[0].observation_id == str(row.id)


def test_dismissed_observation_feeds_no_chain_and_never_resurfaces(db_session, learner, monkeypatch):
    """D5: learner refusal removes the observation from every chain, and the same
    still-true condition does not re-create it."""
    skill = _FakeSkill()
    _wire(monkeypatch, skill, _view(state=asrt.WEAK), evidence=[str(uuid.uuid4())])
    obs.refresh_observations(db_session, learner.id)
    row = db_session.query(MentorObservation).one()
    assert obs.dismiss(db_session, learner.id, row.id) is True

    recs = obs.recommendations(db_session, learner.id)
    assert recs == []
    assert db_session.query(MentorObservation).count() == 1  # not re-created


def test_dismiss_is_owner_scoped(db_session, learner, monkeypatch):
    _wire(monkeypatch, _FakeSkill(), _view(state=asrt.WEAK), evidence=[str(uuid.uuid4())])
    obs.refresh_observations(db_session, learner.id)
    row = db_session.query(MentorObservation).one()
    assert obs.dismiss(db_session, uuid.uuid4(), row.id) is False
    db_session.refresh(row)
    assert row.dismissed_at is None
