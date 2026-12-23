# Praxis924 — representative goals keep mapping (fix-first-learner-onboarding 3.4).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The 2026-12-20 audit (F2) found the audit JD mapping 0 of 9 requirements, with a path of 0
actions, and nothing in the test suite noticed. Four representative goals, planned against the
APPROVED taxonomy seeded onto a curriculum that uses the real path slugs:

  * the audit's Python backend JD (recorded LLM extraction, 9 requirements);
  * a certification syllabus (recorded LLM extraction);
  * a fresher's Python technology goal;
  * a JavaScript technology goal.

For each: at least 70% of requirements map to a skill, and the path has at least 5 lesson
actions. The JD must map at least 7 of its 9.

The recorded extractions live in `fixtures/goal_mapping/`. Their mapping fields were stripped,
so this test exercises the real mapper (`build_path`'s late mapping) on every run, while the
LLM step stays deterministic.
"""
import json
import math
import uuid
from pathlib import Path

import pytest

from app.domains.curriculum.models.content import (
    ContentItem, ContentStatus, Domain, Framework, LearningLevel, Technology,
)
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.models.goal import GoalTarget
from app.domains.learning.services import skill_taxonomy as tx
from app.domains.learning.services.goal_path_service import goal_path_service
from app.scripts.seed_skill_taxonomy import seed

FIXTURES = Path(__file__).parent / "fixtures" / "goal_mapping"
FOUNDATION_PATHS = {"python-basics", "control-structures-and-functions", "javascript-basics"}
MIN_SHARE, MIN_LESSON_ACTIONS = 0.7, 5


@pytest.fixture(scope="module")
def taxonomy():
    return tx.load()


def _tech(db, slug, name):
    tech = db.query(Technology).filter(Technology.slug == slug).first()
    if tech is None:
        tech = Technology(name=name, slug=slug)
        db.add(tech)
        db.flush()
    return tech


def _curriculum(db, taxonomy):
    """Two published lessons under every path the taxonomy covers for Python and JavaScript,
    then the real seed, which tags them through `covers:`."""
    sfx = uuid.uuid4().hex[:6]
    by_file = {"python.yaml": "python", "javascript.yaml": "javascript", "_shared.yaml": "python"}
    paths: dict[str, set[str]] = {"python": set(), "javascript": set()}
    for s in taxonomy.skills.values():
        tech = by_file.get(Path(s.source_file).name)
        if tech is None or s.status != "active":
            continue
        for c in s.covers:
            if c.lesson is None and "aspnet" not in c.path:
                paths[tech].add(c.path)
    for tech_slug, slugs in paths.items():
        tech = _tech(db, tech_slug, tech_slug.title())
        dom = Domain(technology_id=tech.id, name="Core", slug=f"core-{sfx}", kind="core")
        db.add(dom)
        db.flush()
        for i, p in enumerate(sorted(slugs)):
            fw = Framework(domain_id=dom.id, name=p.replace("-", " ").title(), slug=p, order_index=i,
                           learning_level=(LearningLevel("Foundation") if p in FOUNDATION_PATHS
                                           else LearningLevel("Intermediate")))
            db.add(fw)
            db.flush()
            for j in range(2):
                db.add(ContentItem(framework_id=fw.id, title=f"{p} {j}", slug=f"{p}-{j}-{sfx}",
                                   order_index=j, status=ContentStatus.published))
    db.commit()
    seed(db, taxonomy)


def _learner(db, *, fresher=True, track=None):
    u = User(email=f"map-{uuid.uuid4().hex[:8]}@ex.com", password_hash="x", full_name="M",
             target_role="Dev", learning_track=track,
             experience_level=ExperienceLevel.fresher if fresher else ExperienceLevel("1-3_years"))
    db.add(u)
    db.commit()
    return u


def _recorded_goal(db, user, name):
    fx = json.loads((FIXTURES / name).read_text(encoding="utf-8"))
    goal = GoalTarget(user_id=user.id, title=fx["kind"], goal_type="interview_prep",
                      source_type="jd" if fx["kind"] == "jd" else "syllabus", source_text=fx["text"],
                      status="active", extracted_requirements=[{**r, "mapping_status": "unmapped"}
                                                               for r in fx["requirements"]])
    db.add(goal)
    db.commit()
    return goal, len(fx["requirements"])


def _measure(db, goal):
    path = goal_path_service.build_path(db, goal=goal)
    reqs = path["requirements"]
    mapped = sum(1 for r in reqs if r.get("mapped_skill_id"))
    lessons = [a for a in path["path"] if a.get("lesson_id")]
    return path, len(reqs), mapped, lessons


def _assert_floor(n_reqs, mapped, lessons, label):
    assert n_reqs > 0, f"{label}: no requirements"
    assert mapped >= math.ceil(MIN_SHARE * n_reqs), f"{label}: mapped {mapped}/{n_reqs}"
    assert len(lessons) >= MIN_LESSON_ACTIONS, f"{label}: only {len(lessons)} lesson actions"


def test_audit_python_backend_jd(db_session, taxonomy):
    _curriculum(db_session, taxonomy)
    goal, recorded = _recorded_goal(db_session, _learner(db_session), "python_backend_jd.json")
    _, n, mapped, lessons = _measure(db_session, goal)
    assert recorded == n == 9
    assert mapped >= 7, f"audit JD mapped {mapped}/9"
    _assert_floor(n, mapped, lessons, "audit JD")


def test_certification_syllabus(db_session, taxonomy):
    _curriculum(db_session, taxonomy)
    goal, _ = _recorded_goal(db_session, _learner(db_session), "python_certification_syllabus.json")
    _, n, mapped, lessons = _measure(db_session, goal)
    _assert_floor(n, mapped, lessons, "certification syllabus")


def test_fresher_python_technology_goal(db_session, taxonomy):
    _curriculum(db_session, taxonomy)
    user = _learner(db_session, fresher=True, track="python")
    goal = goal_path_service.create_from_intent(
        db_session, user_id=user.id, goal_type="skill_enhancement", technology_slug="python")
    _, n, mapped, lessons = _measure(db_session, goal)
    _assert_floor(n, mapped, lessons, "fresher Python")
    # A fresher starts in Foundation material, not in FastAPI or GenAI.
    first_fw = (db_session.query(Framework.slug).join(ContentItem, ContentItem.framework_id == Framework.id)
                .filter(ContentItem.id == uuid.UUID(str(lessons[0]["lesson_id"]))).scalar())
    assert first_fw in FOUNDATION_PATHS, first_fw


def test_javascript_technology_goal(db_session, taxonomy):
    _curriculum(db_session, taxonomy)
    user = _learner(db_session, fresher=False, track="javascript")
    goal = goal_path_service.create_from_intent(
        db_session, user_id=user.id, goal_type="skill_enhancement", technology_slug="javascript")
    _, n, mapped, lessons = _measure(db_session, goal)
    _assert_floor(n, mapped, lessons, "JavaScript")
