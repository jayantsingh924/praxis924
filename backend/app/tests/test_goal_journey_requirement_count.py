# Praxis924 — every required skill is on the goal journey, even when its lessons are shared.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Found by dashboard-goal-progress.spec.ts (2026-12-25): the dashboard said "Requirements
1/5" while /goal and `summary.required_skills` said 6.

The Goal Path emits each lesson ONCE, under the first skill that needs it (so a learner never
sees one lesson twice). A required skill whose lessons are ALL shared with an earlier skill
therefore had no path item — and the journey, built from path items, dropped it. The fix keeps
one journey entry per required skill, counting that skill's own lessons.
"""
import uuid
from datetime import datetime, timezone

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.models.progress import LessonProgress
from app.domains.learning.repositories.skill_repository import skill_repository
from app.domains.learning.services import current_journey
from app.domains.learning.services.goal_path_service import goal_path_service

NOW = datetime(2026, 12, 25, tzinfo=timezone.utc)
JD = """Backend Engineer

You will own HTTP API design end to end. Strong error handling is required.
"""


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _setup(db):
    s = _sfx()
    t = Technology(name=f"Py-{s}", slug=f"py-{s}")
    db.add(t)
    db.commit()
    d = Domain(technology_id=t.id, name=f"Web-{s}", slug=f"web-{s}", kind="specialization")
    db.add(d)
    db.commit()
    fw = Framework(domain_id=d.id, name=f"REST-{s}", slug=f"rest-{s}")
    db.add(fw)
    db.commit()

    api = skill_repository.upsert_canonical_skill(
        db, slug="http-api-design", name="HTTP API Design", description="HTTP API Design")
    err = skill_repository.upsert_canonical_skill(
        db, slug="error-handling", name="Error Handling", description="Error Handling")
    lessons = []
    for title in ("Designing Endpoints", "Errors in Endpoints"):
        lesson = ContentItem(framework_id=fw.id, title=title, status=ContentStatus.published,
                             slug=f"{title.lower().replace(' ', '-')}-{_sfx()}")
        db.add(lesson)
        db.commit()
        db.refresh(lesson)
        lessons.append(lesson)
    # Both lessons teach BOTH skills: Error Handling owns no lesson of its own.
    for lesson in lessons:
        skill_repository.tag_lesson_skill(db, content_item_id=lesson.id, skill_id=api.id)
        skill_repository.tag_lesson_skill(db, content_item_id=lesson.id, skill_id=err.id)
    db.commit()

    user = User(email=f"gj-{_sfx()}@ex.com", password_hash="x", full_name="L",
                experience_level=ExperienceLevel.fresher, target_role="Backend Engineer")
    db.add(user)
    db.commit()
    db.refresh(user)
    goal = goal_path_service.create_from_jd(db, user_id=user.id, jd_text=JD, title="Backend Engineer")
    return user, goal, lessons


def test_a_requirement_with_only_shared_lessons_stays_on_the_journey(db_session):
    user, goal, _lessons = _setup(db_session)
    path = goal_path_service.build_path(db_session, goal=goal, now=NOW)
    required = {g["skill_name"] for g in path["gaps"]}
    assert {"HTTP API Design", "Error Handling"} <= required
    # Premise: the path lists every lesson once, all under whichever skill came first, so
    # exactly one of the two required skills has no path item of its own.
    with_items = {i["skill_name"] for i in path["path"] if i["action"] == "learn"}
    orphaned = {"HTTP API Design", "Error Handling"} - with_items
    assert len(orphaned) == 1, f"premise: one skill owns both lessons ({with_items})"
    orphan = orphaned.pop()

    journey = current_journey.resolve(db_session, user, NOW)
    names = [p["name"] for p in journey["paths"]]
    assert sorted(names) == sorted(required), "one journey entry per required skill"
    assert len(names) == len(set(names)), "and never twice"
    shared = next(p for p in journey["paths"] if p["name"] == orphan)
    assert shared["total"] == 2 and shared["done"] == 0 and not shared["completed"]


def test_finishing_the_shared_lessons_completes_both_requirements(db_session):
    user, _goal, lessons = _setup(db_session)
    for lesson in lessons:
        db_session.add(LessonProgress(user_id=user.id, lesson_id=lesson.id, completed=True, completed_at=NOW))
    db_session.commit()

    journey = current_journey.resolve(db_session, user, NOW)
    by_name = {p["name"]: p for p in journey["paths"]}
    assert by_name["HTTP API Design"]["completed"]
    assert by_name["Error Handling"]["completed"], "the shared lessons evidence it too"
