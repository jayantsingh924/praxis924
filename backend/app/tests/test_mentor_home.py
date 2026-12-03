# Praxis924 — Mentor Dashboard composer tests (Lucy Everywhere S3, add-lucy-presence-s3).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""S3 guards: the ratified D-4 formula verbatim (weights, provisional cap); readiness is
rung-transition-stable (fingerprint cache) and honestly absent on thin evidence; the
narrative claims only measured activity + standing and is silent on a silent week; the
digest is pure counts and absent at zero; the payload contract is frozen."""
import uuid

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from app.domains.learning.models.challenge import LessonChallenge, ChallengeAttempt
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, Technology
from app.domains.learning.models.learner_readiness import LearnerReadiness
from app.domains.learning.models.learner_state import LearnerSkillState
from app.domains.learning.models.progress import ExerciseAttempt
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.repositories.mastery_repository import mastery_repository as mastery
from app.domains.learning.repositories.skill_repository import skill_repository as skills
from app.domains.mentor.services import mentor_home as mh


def _sfx():
    return uuid.uuid4().hex[:8]


NOW = datetime(2026, 7, 28, 12, 0, tzinfo=timezone.utc)


@dataclass
class _View:
    skill_id: str
    rung: str
    provisional: bool
    retrievability: float


# ── D-4 formula vectors (ratified weights, verbatim) ────────────────────────────────


def test_d4_weights_and_mean():
    views = [
        _View("a", "mastery", False, 1.0),   # 1.0
        _View("b", "firm", False, 1.0),      # 0.75
        _View("c", "soft", False, 1.0),      # 0.4
        _View("d", "silent", False, 1.0),    # 0.0
    ]
    assert mh.d4_value(views) == round((1.0 + 0.75 + 0.4 + 0.0) / 4, 4)


def test_d4_provisional_caps_at_firm_weight():
    assert mh.d4_value([_View("a", "mastery", True, 1.0)]) == mh.PROVISIONAL_CAP


def test_d4_retrievability_scales_the_weight():
    assert mh.d4_value([_View("a", "firm", False, 0.5)]) == round(0.75 * 0.5, 4)


# ── fixtures ────────────────────────────────────────────────────────────────────────


def _stack(db, *, track: str):
    """Technology(track) → Domain → Framework → published lesson, plus the learner on it."""
    s = _sfx()
    t = Technology(name=f"T-{s}", slug=track); db.add(t); db.commit(); db.refresh(t)
    d = Domain(technology_id=t.id, name=f"D-{s}", slug=f"d-{s}", kind="specialization")
    db.add(d); db.commit(); db.refresh(d)
    fw = Framework(domain_id=d.id, name=f"F-{s}", slug=f"f-{s}"); db.add(fw); db.commit(); db.refresh(fw)
    lesson = ContentItem(framework_id=fw.id, title=f"L-{s}", slug=f"l-{s}", status=ContentStatus.published)
    db.add(lesson); db.commit(); db.refresh(lesson)
    u = User(email=f"mh-{s}@ex.com", password_hash="x", full_name="MH",
             experience_level=ExperienceLevel.fresher, target_role="Dev", learning_track=track)
    db.add(u); db.commit(); db.refresh(u)
    return t, lesson, u


def _measured_skill(db, lesson, user, name: str, *, attempts: int = 1):
    """A skill taught by `lesson`, with `attempts` correct evidence rows for `user`."""
    sk = skills.create_skill_node(db, framework_id=None, name=name, slug=f"{name.lower()}-{_sfx()}")
    skills.tag_lesson_skill(db, content_item_id=lesson.id, skill_id=sk.id)
    for i in range(attempts):
        # Each attempt is a first try on a DISTINCT item (first_try_rate stays 1.0), so
        # enough correct evidence actually reaches developing/strong in the fixture.
        mastery.apply_attempt_evidence(db, user_id=user.id, skill_id=sk.id, correct=True,
                                       at=NOW - timedelta(hours=attempts - i),
                                       is_first_attempt_on_item=True)
    return sk


# ── readiness: scope, thin evidence, stability ──────────────────────────────────────


def test_readiness_needs_three_measured_skills(db_session):
    db = db_session
    track = f"tr-{_sfx()}"
    _t, lesson, user = _stack(db, track=track)
    _measured_skill(db, lesson, user, "One")
    _measured_skill(db, lesson, user, "Two")
    assert mh.home(db, user, NOW)["readiness"] is None   # 2 measured < 3 ⇒ honest absence


def test_readiness_scopes_to_track_technology(db_session):
    db = db_session
    track = f"tr-{_sfx()}"
    t, lesson, user = _stack(db, track=track)
    for n in ("A", "B", "C"):
        _measured_skill(db, lesson, user, n)
    # A measured skill taught only under ANOTHER technology must not enter the scope.
    _t2, lesson2, _u2 = _stack(db, track=f"other-{_sfx()}")
    other = _measured_skill(db, lesson2, user, "Elsewhere")
    r = mh.home(db, user, NOW)["readiness"]
    assert r is not None
    assert r["technology"] == t.name
    assert r["skill_count"] == 3   # A/B/C only — "Elsewhere" excluded
    assert 0.0 <= r["value"] <= 1.0
    assert other is not None


def test_readiness_is_stable_until_a_rung_changes(db_session):
    db = db_session
    track = f"tr-{_sfx()}"
    _t, lesson, user = _stack(db, track=track)
    grow = _measured_skill(db, lesson, user, "Grow")
    for n in ("B", "C"):
        _measured_skill(db, lesson, user, n)

    first = mh.home(db, user, NOW)["readiness"]
    assert first is not None

    # Plant a sentinel in the cache: with rungs unchanged, later reads (retrievability
    # drifted 3 days) must serve the STORED value — the number never jitters mid-rung.
    row = db.query(LearnerReadiness).filter(LearnerReadiness.user_id == user.id).one()
    row.value = 0.4242
    db.commit()
    later = NOW + timedelta(days=3)
    assert mh.home(db, user, later)["readiness"]["value"] == 0.4242

    # A rung transition (silent → soft via more evidence) changes the fingerprint ⇒ recompute.
    before = mastery.get_state_view(db, user.id, grow.id, later).rung
    for i in range(4):
        mastery.apply_attempt_evidence(db, user_id=user.id, skill_id=grow.id, correct=True,
                                       at=later - timedelta(minutes=10 - i),
                                       is_first_attempt_on_item=True)
    after = mastery.get_state_view(db, user.id, grow.id, later).rung
    assert after != before   # the transition this test depends on actually happened
    recomputed = mh.home(db, user, later)["readiness"]["value"]
    assert recomputed != 0.4242


def test_readiness_absent_without_track(db_session):
    db = db_session
    _t, lesson, user = _stack(db, track=f"tr-{_sfx()}")
    user.learning_track = ""
    db.commit()
    assert mh.home(db, user, NOW)["readiness"] is None


# ── narrative: facts only, capped, silent week ⇒ silence ────────────────────────────


def _attempt_rows(db, user, exercise, n: int, *, correct: bool, at: datetime):
    for _ in range(n):
        db.add(ExerciseAttempt(user_id=user.id, exercise_id=exercise.id, is_correct=correct,
                               created_at=at))
    db.commit()


def test_narrative_names_advanced_and_needs_evidence(db_session):
    db = db_session
    _t, lesson, user = _stack(db, track=f"tr-{_sfx()}")
    strong = _measured_skill(db, lesson, user, "Strong", attempts=5)   # developing/strong state
    weak = _measured_skill(db, lesson, user, "Weakling", attempts=1)   # below the floor
    ex = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question="q", skill_id=strong.id)
    db.add(ex); db.commit(); db.refresh(ex)
    _attempt_rows(db, user, ex, mh.ADVANCED_MIN_CORRECT, correct=True, at=NOW - timedelta(days=1))

    nar = mh.home(db, user, NOW)["narrative"]
    assert [a["name"] for a in nar["advanced"]] == ["Strong"]
    assert nar["advanced"][0]["correct_attempts"] >= mh.ADVANCED_MIN_CORRECT
    assert len(nar["needs_evidence"]) == 1
    entry = nar["needs_evidence"][0]
    assert entry["name"] == "Weakling" and entry["reason_codes"]
    assert weak is not None


def test_silent_week_produces_silence(db_session):
    db = db_session
    _t, lesson, user = _stack(db, track=f"tr-{_sfx()}")
    # Touched + weak — but ALL evidence is older than the window: no claims at all.
    sk = _measured_skill(db, lesson, user, "Old", attempts=1)
    ex = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question="q", skill_id=sk.id)
    db.add(ex); db.commit(); db.refresh(ex)
    _attempt_rows(db, user, ex, 2, correct=True, at=NOW - timedelta(days=30))

    out = mh.home(db, user, NOW)
    assert out["narrative"] == {"advanced": [], "needs_evidence": []}
    assert out["digest"] is None


# ── digest: pure counts; challenge submits only ─────────────────────────────────────


def test_digest_counts_the_window(db_session):
    db = db_session
    _t, lesson, user = _stack(db, track=f"tr-{_sfx()}")
    sk = _measured_skill(db, lesson, user, "Count")
    ex = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question="q", skill_id=sk.id)
    ch = LessonChallenge(lesson_id=lesson.id, order_index=0, title="Ch", is_generated=True, skill_id=sk.id)
    db.add_all([ex, ch]); db.commit(); db.refresh(ex); db.refresh(ch)

    _attempt_rows(db, user, ex, 2, correct=True, at=NOW - timedelta(days=1))
    _attempt_rows(db, user, ex, 1, correct=False, at=NOW - timedelta(days=2))
    db.add(ChallengeAttempt(user_id=user.id, challenge_id=ch.id, lesson_id=lesson.id, code="x",
                            is_submit=True, passed=True, created_at=NOW - timedelta(days=1)))
    db.add(ChallengeAttempt(user_id=user.id, challenge_id=ch.id, lesson_id=lesson.id, code="x",
                            is_submit=False, passed=False, created_at=NOW - timedelta(days=1)))   # a Run — not counted
    db.commit()

    d = mh.home(db, user, NOW)["digest"]
    assert d == {
        "attempts": 4,            # 3 exercise + 1 submit (the Run is excluded)
        "correct": 3,             # 2 correct exercise + 1 passed submit
        "challenges_passed": 1,
        "skills_practiced": 1,
        "active_days": 2,
    }


# ── read-only proof + contract freeze ───────────────────────────────────────────────


def test_home_writes_only_the_readiness_cache(db_session):
    db = db_session
    _t, lesson, user = _stack(db, track=f"tr-{_sfx()}")
    for n in ("A", "B", "C"):
        _measured_skill(db, lesson, user, n)
    before = (db.query(LearnerSkillState).count(), db.query(ExerciseAttempt).count(),
              db.query(ChallengeAttempt).count())
    mh.home(db, user, NOW)
    after = (db.query(LearnerSkillState).count(), db.query(ExerciseAttempt).count(),
             db.query(ChallengeAttempt).count())
    assert after == before
    assert db.query(LearnerReadiness).filter(LearnerReadiness.user_id == user.id).count() == 1


def test_response_schema_freeze():
    from app.domains.mentor.api.mentor import DigestOut, MentorHomeOut, NarrativeAdvancedOut, NarrativeNeedsOut, NarrativeOut, ReadinessOut
    assert set(MentorHomeOut.model_fields) == {
        "policy_version", "generated_at", "narrative", "readiness", "digest",
    }
    assert set(NarrativeOut.model_fields) == {"advanced", "needs_evidence"}
    assert set(NarrativeAdvancedOut.model_fields) == {"skill_id", "name", "correct_attempts"}
    assert set(NarrativeNeedsOut.model_fields) == {"skill_id", "name", "state", "reason_codes"}
    assert set(ReadinessOut.model_fields) == {"technology", "value", "skill_count"}
    assert set(DigestOut.model_fields) == {
        "attempts", "correct", "challenges_passed", "skills_practiced", "active_days",
    }
