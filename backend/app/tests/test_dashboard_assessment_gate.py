# Praxis924 — the dashboard must ask before it recommends.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""With an active goal whose skills have no evidence, a lesson recommendation is a guess
dressed as a plan — Praxis has not yet earned the right to say what this learner should study.

The dashboard therefore shows the diagnostic offer INSTEAD of Today's Mission until the
evidence exists. The dashboard itself decides nothing: it renders the same `DiagnosticPanel`
`/goal` uses, and that panel reports whether anything is still pending. These tests pin the
server-side contract that behaviour rests on, plus a source guard against a second diagnostic
implementation appearing.

The transition that matters is the LAST one — `1 -> 0 -> mission` — because that is where a
gate silently stays closed forever.
"""
import pathlib
import uuid
from datetime import datetime, timezone

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, Technology
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.repositories.skill_repository import skill_repository
from app.domains.learning.services import diagnostic_service as dx
from app.domains.learning.services.goal_path_service import goal_path_service
from app.domains.learning.services.mission_composer import mission_composer

NOW = datetime(2026, 8, 22, tzinfo=timezone.utc)
JD = """Backend Engineer

You will own HTTP API Design and Error Handling end to end.
"""


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _learner(db) -> User:
    u = User(email=f"dg-{_sfx()}@ex.com", password_hash="x", full_name="L",
             experience_level=ExperienceLevel.fresher, target_role="Dev")
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _world(db):
    s = _sfx()
    t = Technology(name=f"T-{s}", slug=f"t-{s}")
    db.add(t)
    db.commit()
    d = Domain(technology_id=t.id, name="Core", slug=f"core-{s}", kind="core")
    db.add(d)
    db.commit()
    fw = Framework(domain_id=d.id, name="REST", slug=f"rest-{s}")
    db.add(fw)
    db.commit()
    out = {}
    for slug, name in [("http-api-design", "HTTP API Design"), ("error-handling", "Error Handling")]:
        skill = skill_repository.upsert_canonical_skill(db, slug=slug, name=name, description=name)
        lesson = ContentItem(framework_id=fw.id, title=f"{name} lesson", slug=f"{slug}-{_sfx()}",
                             status=ContentStatus.published)
        db.add(lesson)
        db.commit()
        db.refresh(lesson)
        skill_repository.tag_lesson_skill(db, content_item_id=lesson.id, skill_id=skill.id)
        for i in range(5):
            db.add(Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq,
                            question=f"{name} Q{i}", skill_id=skill.id, order_index=i))
        db.commit()
        out[slug] = skill
    return out


def _assess(db, user, skill, *, correct=True):
    """Answer this skill's items until the Assertion Policy can speak."""
    for _ in range(dx.MAX_ITEMS_PER_SKILL):
        picked = dx.select_items(db, user_id=user.id, skill_id=skill.id, now=NOW)
        if not picked["items"]:
            break
        state = dx.record_answer(db, user_id=user.id, exercise=picked["items"][0],
                                 is_correct=correct, answer="a", now=NOW)
        if state["assessed"]:
            break


def _pending(db, user) -> int:
    """What the panel reports: skills still awaiting assessment that HAVE items to ask."""
    n = 0
    for gap in goal_path_service.build_path(
            db, goal=goal_path_service.active_for_user(db, user.id), now=NOW)["gaps"]:
        if gap["status"] != "needs_assessment":
            continue
        if dx.select_items(db, user_id=user.id, skill_id=uuid.UUID(gap["skill_id"]), now=NOW)["items"]:
            n += 1
    return n


def test_unassessed_goal_has_something_to_offer(db_session):
    """1 — an active goal with no evidence must produce a diagnostic offer, which is what the
    dashboard renders in place of a mission."""
    _world(db_session)
    user = _learner(db_session)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="BE")

    assert _pending(db_session, user) == 2


def test_assessing_one_of_two_leaves_the_gate_closed(db_session):
    """5 — half-done is not done. The mission must stay hidden while anything is unassessed."""
    w = _world(db_session)
    user = _learner(db_session)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="BE")

    _assess(db_session, user, w["http-api-design"])

    assert _pending(db_session, user) == 1


def test_assessing_everything_opens_the_gate_and_yields_a_mission(db_session):
    """3 + 4 — the transition that actually matters. A gate with no exit is worse than no gate:
    the learner would be asked forever and never reach a lesson."""
    w = _world(db_session)
    user = _learner(db_session)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="BE")

    _assess(db_session, user, w["http-api-design"])
    # One gap: with both proven there is truly nothing to do (the test below).
    _assess(db_session, user, w["error-handling"], correct=False)

    assert _pending(db_session, user) == 0
    path = goal_path_service.build_path(
        db_session, goal=goal_path_service.active_for_user(db_session, user.id), now=NOW)
    assert path["summary"]["needs_assessment"] == 0
    mission = mission_composer.compose(db_session, user, NOW)
    assert mission.warming_up is False and mission.items, "the mission must appear once evidence exists"


def test_proving_everything_leaves_no_lesson_to_recommend(db_session):
    """The composer must not invent work; the dashboard then says every skill is shown."""
    w = _world(db_session)
    user = _learner(db_session)
    goal = goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="BE")
    for skill in w.values():
        _assess(db_session, user, skill)

    path = goal_path_service.build_path(db_session, goal=goal, now=NOW)
    assert path["summary"]["already_strong"] == 2 and path["path"] == []
    assert mission_composer.compose(db_session, user, NOW).items == []


def test_dashboard_reuses_the_one_diagnostic_component(db_session):
    """2 — a source guard, in the spirit of this repo's other contract tests. Two diagnostic
    surfaces would drift, and the second one would be the one nobody updates."""
    root = pathlib.Path(__file__).resolve().parents[3] / "frontend" / "src"
    dashboard = (root / "app" / "(dashboard)" / "dashboard" / "page.tsx").read_text(encoding="utf-8")
    assert "components/diagnostic-panel" in dashboard, "dashboard must import the shared panel"
    # It must not fetch or grade diagnostics itself.
    for forbidden in ("/diagnostic/answer", "diagnosticService.answer"):
        assert forbidden not in dashboard, f"dashboard re-implements diagnostics: {forbidden}"
