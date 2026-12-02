# Praxis924 — Lucy lesson-context tests (Lucy Everywhere S2, OpenSpec add-lucy-presence-s2).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""S2-1 guards: taught-skill annotation matches the single StateView derivation; untagged
lessons answer honestly (empty skills, null challenge, no error); draft lessons 404; the
endpoint writes nothing; the response contract is frozen additive-only."""
import uuid
from datetime import datetime, timezone

from app.domains.learning.models.challenge import LessonChallenge
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.learning.models.learner_state import LearnerSkillState
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.repositories.mastery_repository import mastery_repository as mastery
from app.domains.learning.repositories.skill_repository import skill_repository as skills
from app.domains.learning.services import practice_service as ps


def _sfx():
    return uuid.uuid4().hex[:8]


def _fixture(db, status=ContentStatus.published):
    s = _sfx()
    t = Technology(name=f"Py-{s}", slug=f"py-{s}"); db.add(t); db.commit(); db.refresh(t)
    d = Domain(technology_id=t.id, name=f"W-{s}", slug=f"w-{s}", kind="specialization")
    db.add(d); db.commit(); db.refresh(d)
    fw = Framework(domain_id=d.id, name=f"F-{s}", slug=f"f-{s}"); db.add(fw); db.commit(); db.refresh(fw)
    lesson = ContentItem(framework_id=fw.id, title=f"L-{s}", slug=f"l-{s}", status=status)
    db.add(lesson); db.commit(); db.refresh(lesson)
    u = User(email=f"lc-{s}@ex.com", password_hash="x", full_name="LC",
             experience_level=ExperienceLevel.fresher, target_role="Dev")
    db.add(u); db.commit(); db.refresh(u)
    return lesson, u


T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)


def test_context_annotates_taught_skills_and_picks_challenge(db_session):
    db = db_session
    lesson, user = _fixture(db)
    sk = skills.create_skill_node(db, framework_id=None, name="Ctx", slug=f"ctx-{_sfx()}")
    skills.tag_lesson_skill(db, content_item_id=lesson.id, skill_id=sk.id)
    mastery.apply_attempt_evidence(db, user_id=user.id, skill_id=sk.id, correct=True, at=T0,
                                   is_first_attempt_on_item=True)
    first = LessonChallenge(lesson_id=lesson.id, order_index=0, title="First", is_generated=True)
    db.add(first)
    db.add(LessonChallenge(lesson_id=lesson.id, order_index=1, title="Second", is_generated=True))
    db.add(LessonChallenge(lesson_id=lesson.id, order_index=2, title="Ungen", is_generated=False))
    db.commit(); db.refresh(first)

    ctx = ps.lesson_context(db, user.id, lesson.id)
    assert ctx["policy_version"] == ps.POLICY_VERSION and ctx["generated_at"] is not None
    assert len(ctx["skills"]) == 1
    entry = ctx["skills"][0]
    view = mastery.get_state_view(db, user.id, sk.id, datetime.now(timezone.utc))
    assert (entry["state"], entry["rung"], entry["provisional"]) == (view.state, view.rung, view.provisional)
    assert entry["reason_codes"] == ps.reason_codes(view)
    assert ctx["challenge"] == {"challenge_id": str(first.id), "title": "First"}   # deterministic pick


def test_untagged_lesson_is_honest_not_an_error(db_session):
    db = db_session
    lesson, user = _fixture(db)
    ctx = ps.lesson_context(db, user.id, lesson.id)
    assert ctx["skills"] == []
    assert ctx["challenge"] is None


def test_draft_lesson_404s(db_session):
    import pytest
    from app.core.exceptions import ResourceNotFoundError
    db = db_session
    lesson, user = _fixture(db, status=ContentStatus.draft)
    with pytest.raises(ResourceNotFoundError):
        ps.lesson_context(db, user.id, lesson.id)


def test_context_writes_nothing(db_session):
    db = db_session
    lesson, user = _fixture(db)
    before = (db.query(LearnerSkillState).count(), db.query(LessonChallenge).count())
    ps.lesson_context(db, user.id, lesson.id)
    after = (db.query(LearnerSkillState).count(), db.query(LessonChallenge).count())
    assert after == before


def test_response_schema_freeze():
    from app.domains.mentor.api.mentor import LessonContextChallengeOut, LessonContextOut, LessonContextSkillOut
    # Additive-only, as the docstring promises. `lesson_state` + its confidence and
    # `challenge_proven` were added by Slice 3C so every Lucy surface reads the SAME
    # canonical completion state as the lesson and practice pages instead of deriving
    # its own. All three default, so existing consumers are unaffected — but the freeze
    # still had to be updated deliberately, which is the point of this test.
    assert set(LessonContextOut.model_fields) == {
        "policy_version", "generated_at", "lesson_id", "skills", "challenge",
        "lesson_state", "lesson_state_confidence", "challenge_proven",
    }
    assert set(LessonContextSkillOut.model_fields) == {
        "skill_id", "slug", "name", "state", "rung", "provisional", "attempts", "reason_codes",
    }
    assert set(LessonContextChallengeOut.model_fields) == {"challenge_id", "title"}
