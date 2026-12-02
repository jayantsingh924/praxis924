# Praxis924 — Topic Practice discovery tests (OpenSpec add-topic-practice).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""First coverage of the practice read-surface. Guards the ratified policy:
D6 eligibility gates · S4 deterministic ordering · evidence-honest annotation (TP-7
reason codes) · TP-8 snapshot · NULL-tolerance · read-only-by-construction · and the
response contracts (schema-freeze, additive-only from day one)."""
import uuid
from datetime import datetime, timezone

import pytest

from app.domains.learning.models.challenge import ChallengeAttempt, LessonChallenge
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, Technology
from app.domains.learning.models.learner_state import LearnerSkillState
from app.domains.learning.models.progress import LessonProgress
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.repositories.mastery_repository import mastery_repository as mastery
from app.domains.learning.repositories.skill_repository import skill_repository as skills
from app.domains.learning.services import practice_service as ps


def _sfx():
    return uuid.uuid4().hex[:8]


def _framework(db):
    s = _sfx()
    t = Technology(name=f"Py-{s}", slug=f"py-{s}"); db.add(t); db.commit(); db.refresh(t)
    d = Domain(technology_id=t.id, name=f"W-{s}", slug=f"w-{s}", kind="specialization")
    db.add(d); db.commit(); db.refresh(d)
    fw = Framework(domain_id=d.id, name=f"F-{s}", slug=f"f-{s}"); db.add(fw); db.commit(); db.refresh(fw)
    return fw


def _lesson(db, fw, status=ContentStatus.published):
    lesson = ContentItem(framework_id=fw.id, title=f"L-{_sfx()}", slug=f"l-{_sfx()}", status=status)
    db.add(lesson); db.commit(); db.refresh(lesson)
    return lesson


def _challenge(db, lesson, skill_id=None, generated=True, difficulty="Easy", order_index=0):
    row = LessonChallenge(
        lesson_id=lesson.id, order_index=order_index, title=f"C-{_sfx()}",
        skill_id=skill_id, is_generated=generated, difficulty=difficulty,
    )
    db.add(row); db.commit(); db.refresh(row)
    return row


def _learner(db):
    u = User(email=f"tp-{_sfx()}@ex.com", password_hash="x", full_name="TP",
             experience_level=ExperienceLevel.fresher, target_role="Dev")
    db.add(u); db.commit(); db.refresh(u)
    return u


def _skill(db, name):
    return skills.create_skill_node(db, framework_id=None, name=name, slug=f"{name.lower()}-{_sfx()}")


def _submit(db, user, challenge, passed=True):
    db.add(ChallengeAttempt(user_id=user.id, challenge_id=challenge.id, lesson_id=challenge.lesson_id,
                            code="x", is_submit=True, passed=passed, feedback=""))
    db.commit()


T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)


# --- D6 gates + NULL-tolerance ------------------------------------------------

def test_index_applies_d6_gates_and_ignores_untagged(db_session):
    db = db_session
    fw = _framework(db)
    user = _learner(db)
    sk_ok, sk_draft, sk_ungen = _skill(db, "Ok"), _skill(db, "Draft"), _skill(db, "Ungen")

    _challenge(db, _lesson(db, fw), skill_id=sk_ok.id)                                  # eligible
    _challenge(db, _lesson(db, fw, status=ContentStatus.draft), skill_id=sk_draft.id)   # draft lesson
    _challenge(db, _lesson(db, fw), skill_id=sk_ungen.id, generated=False)              # ungenerated
    _challenge(db, _lesson(db, fw), skill_id=None)                                      # untagged

    idx = ps.skills_index(db, user.id)
    listed = {s["skill_id"] for s in idx["skills"]}
    assert str(sk_ok.id) in listed
    assert str(sk_draft.id) not in listed
    assert str(sk_ungen.id) not in listed
    assert all(s["eligible_challenges"] >= 1 for s in idx["skills"])


def test_detail_excludes_ineligible_and_404s_unknown_topic(db_session):
    db = db_session
    fw = _framework(db)
    user = _learner(db)
    sk = _skill(db, "Mix")
    keep = _challenge(db, _lesson(db, fw), skill_id=sk.id)
    _challenge(db, _lesson(db, fw, status=ContentStatus.draft), skill_id=sk.id)
    _challenge(db, _lesson(db, fw), skill_id=sk.id, generated=False)

    detail = ps.topic_detail(db, user.id, sk.id)
    assert [c["challenge_id"] for c in detail["challenges"]] == [str(keep.id)]

    from app.core.exceptions import ResourceNotFoundError
    with pytest.raises(ResourceNotFoundError):
        ps.topic_detail(db, user.id, uuid.uuid4())


# --- S4 ordering --------------------------------------------------------------

def test_s4_ordering_unsolved_first_then_difficulty_then_stable(db_session):
    db = db_session
    fw = _framework(db)
    user = _learner(db)
    sk = _skill(db, "Order")
    lesson = _lesson(db, fw)
    hard = _challenge(db, lesson, skill_id=sk.id, difficulty="Hard", order_index=0)
    easy = _challenge(db, lesson, skill_id=sk.id, difficulty="Easy", order_index=1)
    med = _challenge(db, lesson, skill_id=sk.id, difficulty="Medium", order_index=2)
    solved_easy = _challenge(db, lesson, skill_id=sk.id, difficulty="Easy", order_index=3)
    _submit(db, user, solved_easy, passed=True)

    detail = ps.topic_detail(db, user.id, sk.id)
    got = [c["challenge_id"] for c in detail["challenges"]]
    assert got == [str(easy.id), str(med.id), str(hard.id), str(solved_easy.id)]
    assert detail["challenges"][-1]["solved"] is True          # visible, last — never hidden

    again = ps.topic_detail(db, user.id, sk.id)
    assert [c["challenge_id"] for c in again["challenges"]] == got   # identical on re-request


# --- Annotation + reason codes (TP-7) + snapshot (TP-8) -----------------------

def test_untouched_skill_reads_unknown_silent_no_evidence(db_session):
    db = db_session
    fw = _framework(db)
    user = _learner(db)
    sk = _skill(db, "Fresh")
    _challenge(db, _lesson(db, fw), skill_id=sk.id)

    idx = ps.skills_index(db, user.id)
    entry = next(s for s in idx["skills"] if s["skill_id"] == str(sk.id))
    assert (entry["state"], entry["rung"], entry["provisional"]) == ("unknown", "silent", True)
    assert entry["reason_codes"] == [ps.NO_EVIDENCE]
    assert idx["policy_version"] == ps.POLICY_VERSION and idx["generated_at"] is not None


def test_reason_codes_derivations():
    """Pure TP-7 table checks over synthetic StateViews — no DB."""
    from app.domains.learning.repositories.mastery_repository import StateView
    mk = lambda **kw: StateView(**{**dict(
        skill_id=uuid.uuid4(), exists=True, p_known=0.5, effective_mastery=0.5,
        certainty=0.5, first_try_rate=1.0, retrievability=1.0, attempts=2,
        distinct_items=2, state="weak", rung="silent", provisional=True), **kw})

    assert ps.reason_codes(mk(exists=False, attempts=0)) == [ps.NO_EVIDENCE]
    assert ps.reason_codes(mk()) == [ps.BUILDING_EVIDENCE]                       # below soft
    assert ps.reason_codes(mk(rung="soft", state="weak")) == [ps.WEAK_SKILL, ps.NO_CHALLENGE_EVIDENCE]
    decayed = mk(rung="firm", state="strong", p_known=0.9, retrievability=0.5, provisional=False)
    assert ps.reason_codes(decayed) == [ps.DECAY_REVIEW]
    on_track = mk(rung="firm", state="strong", provisional=False)
    assert ps.reason_codes(on_track) == [ps.ON_TRACK]


def test_annotation_matches_state_view(db_session):
    db = db_session
    fw = _framework(db)
    user = _learner(db)
    sk = _skill(db, "Match")
    _challenge(db, _lesson(db, fw), skill_id=sk.id)
    for _ in range(3):
        mastery.apply_attempt_evidence(db, user_id=user.id, skill_id=sk.id, correct=True,
                                       at=T0, is_first_attempt_on_item=True)

    idx = ps.skills_index(db, user.id)
    entry = next(s for s in idx["skills"] if s["skill_id"] == str(sk.id))
    view = mastery.get_state_view(db, user.id, sk.id, datetime.now(timezone.utc))
    assert entry["state"] == view.state and entry["rung"] == view.rung
    assert entry["provisional"] == view.provisional and entry["attempts"] == view.attempts


# --- Read-only proof ----------------------------------------------------------

def test_endpoints_write_nothing(db_session):
    db = db_session
    fw = _framework(db)
    user = _learner(db)
    sk = _skill(db, "Ro")
    ch = _challenge(db, _lesson(db, fw), skill_id=sk.id)
    _submit(db, user, ch, passed=True)

    before = (db.query(LearnerSkillState).count(), db.query(ChallengeAttempt).count(),
              db.query(LessonProgress).count(), db.query(Exercise).count())
    ps.skills_index(db, user.id)
    ps.topic_detail(db, user.id, sk.id)
    after = (db.query(LearnerSkillState).count(), db.query(ChallengeAttempt).count(),
             db.query(LessonProgress).count(), db.query(Exercise).count())
    assert after == before


# --- Schema freeze (additive-only public contract) ----------------------------

def test_response_schema_freeze():
    from app.domains.learning.api.practice import PracticeChallengeOut, PracticeSkillOut, PracticeSkillsIndexOut, PracticeTopicOut
    assert set(PracticeSkillOut.model_fields) == {
        "skill_id", "slug", "name", "description", "state", "rung", "provisional",
        "attempts", "eligible_challenges", "solved_challenges", "reason_codes",
    }
    assert set(PracticeSkillsIndexOut.model_fields) == {"policy_version", "generated_at", "skills"}
    assert set(PracticeChallengeOut.model_fields) == {
        "challenge_id", "title", "difficulty", "lesson_id", "lesson_title", "solved", "attempts",
    }
    assert set(PracticeTopicOut.model_fields) == {"policy_version", "generated_at", "skill", "challenges"}
    # TP-7 vocabulary is additive-only — removing/renaming a code is a policy change.
    assert {ps.NO_EVIDENCE, ps.BUILDING_EVIDENCE, ps.WEAK_SKILL,
            ps.NO_CHALLENGE_EVIDENCE, ps.DECAY_REVIEW, ps.ON_TRACK} == {
        "NO_EVIDENCE", "BUILDING_EVIDENCE", "WEAK_SKILL",
        "NO_CHALLENGE_EVIDENCE", "DECAY_REVIEW", "ON_TRACK",
    }
