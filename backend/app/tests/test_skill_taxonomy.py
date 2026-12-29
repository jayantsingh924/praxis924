# Praxis924 — the canonical skill taxonomy (curriculum_data/skills) and its seed.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Guards OpenSpec fix-first-learner-onboarding tasks 1.2/1.5/1.6:

* the approved taxonomy files are valid on their own (no DB);
* ratified ADR-0022 nodes in the YAML are IDENTICAL to their owner-locked seed scripts;
* the seed tags lessons and exercises, and a second run changes nothing;
* taxonomy aliases reach the basic engine's requirement matcher.
"""
import textwrap
import uuid

import pytest

from app.domains.curriculum.models.content import (
    ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, Technology,
)
from app.domains.learning.models.skill import ContentItemSkill, SkillNode
from app.domains.learning.services import skill_taxonomy as tx
from app.engine.basic.roadmap import BasicRoadmapPolicy
from app.scripts import seed_react_skills, seed_rest_api_skills
from app.scripts.seed_skill_taxonomy import seed


@pytest.fixture(scope="module")
def taxonomy():
    return tx.load()


# ---------------------------------------------------------------- files on their own

def test_approved_taxonomy_is_valid(taxonomy):
    assert len(taxonomy.skills) >= 50
    assert taxonomy.technologies["python"] is True
    assert taxonomy.technologies["aws"] is False   # 1 lesson: below the onboarding threshold


def test_audit_jd_vocabulary_has_skills_with_lessons(taxonomy):
    """The audit's Python-backend JD mapped 0/9. Its core asks must now be active skills."""
    for slug in ("python", "rest-api", "fastapi", "sql", "postgresql", "testing",
                 "object-oriented-programming", "exception-handling"):
        assert taxonomy.skills[slug].status == "active", slug
    for slug in ("git", "docker", "data-structures-and-algorithms"):
        assert taxonomy.skills[slug].status == "planned", slug   # honest gap, still mappable


def test_fresher_python_starts_without_prerequisites(taxonomy):
    assert taxonomy.skills["python"].prerequisites == ()
    assert taxonomy.skills["python"].level == "foundation"
    # Language-level exceptions must not sit behind the FastAPI-only ratified chain.
    assert "response-modeling" not in taxonomy.skills["exception-handling"].prerequisites


def _ratified(taxonomy, slugs):
    return {s: taxonomy.skills[s] for s in slugs}


def test_ratified_rest_nodes_equal_their_seed_script(taxonomy):
    script = {slug: name for slug, name, *_ in seed_rest_api_skills.CANONICAL}
    yaml_nodes = _ratified(taxonomy, script)
    assert all(n.ratified == "ADR-0022" for n in yaml_nodes.values())
    assert {s: n.name for s, n in yaml_nodes.items()} == script
    yaml_edges = {(s, p) for s, n in yaml_nodes.items() for p in n.prerequisites if p in script}
    assert yaml_edges == set(seed_rest_api_skills.EDGES)
    path = seed_rest_api_skills.FRAMEWORK_SLUG
    for lesson, skills in seed_rest_api_skills.LESSON_SKILLS.items():
        for skill in skills:
            assert tx.Cover(path=path, lesson=lesson) in yaml_nodes[skill].covers, (skill, lesson)


def test_ratified_react_nodes_equal_their_seed_script(taxonomy):
    script = {slug: name for slug, name, *_ in seed_react_skills.CANONICAL}
    yaml_nodes = _ratified(taxonomy, script)
    assert all(n.ratified == "ADR-0022" for n in yaml_nodes.values())
    assert {s: n.name for s, n in yaml_nodes.items()} == script
    yaml_edges = {(s, p) for s, n in yaml_nodes.items() for p in n.prerequisites if p in script}
    assert yaml_edges == set(seed_react_skills.EDGES)
    for path, lessons in seed_react_skills.LESSON_SKILLS.items():
        for lesson, skills in lessons.items():
            for skill in skills:
                assert tx.Cover(path=path, lesson=lesson) in yaml_nodes[skill].covers, (skill, lesson)


def _write(tmp_path, body):
    (tmp_path / "t.yaml").write_text(textwrap.dedent(body), encoding="utf-8")
    return tmp_path


def test_load_reports_every_problem(tmp_path):
    _write(tmp_path, """
        skills:
          - {slug: a, name: A, level: foundation, status: active, prerequisites: [b], covers: [{path: p}]}
          - {slug: b, name: B, level: foundation, status: active, prerequisites: [a], covers: [{path: p}]}
          - {slug: c, name: C, level: foundation, status: planned, aliases: [A], covers: [{path: p}]}
          - {slug: d, name: D, level: senior, status: active, prerequisites: [zzz], covers: []}
          - {slug: e, name: E, level: foundation, status: active, covers: [{lesson: no-slash}]}
    """)
    with pytest.raises(tx.TaxonomyError) as err:
        tx.load(tmp_path)
    text = "\n".join(err.value.problems)
    assert "prerequisite cycle" in text
    assert "planned skill must not cover" in text
    assert "used by both a and c" in text
    assert "unknown prerequisite 'zzz'" in text
    assert "level 'senior'" in text
    assert "<path-slug>/<lesson-slug>" in text


def test_assessed_skill_only_when_unambiguous():
    assert tx.assessed_skill({"python"}) == "python"
    assert tx.assessed_skill({"rest-api", "input-modeling"}) is None   # D22: never a guess
    assert tx.assessed_skill(set()) is None


# ---------------------------------------------------------------- seed against a database

def _python_basics(db):
    """A python technology with the real `python-basics` path slug and two of its lessons."""
    tech = db.query(Technology).filter(Technology.slug == "python").first()
    if tech is None:
        tech = Technology(name="Python", slug="python")
        db.add(tech); db.flush()
    dom = Domain(technology_id=tech.id, name="Fundamentals", slug=f"fundamentals-{uuid.uuid4().hex[:6]}",
                 kind="specialization")
    db.add(dom); db.flush()
    fw = Framework(domain_id=dom.id, name="Python Basics", slug="python-basics")
    db.add(fw); db.flush()
    lessons = []
    for i, slug in enumerate(("getting-started-with-python", "variables-and-basic-syntax")):
        item = ContentItem(framework_id=fw.id, title=slug, slug=slug, order_index=i,
                           status=ContentStatus.published)
        db.add(item); db.flush()
        lessons.append(item)
    ex = Exercise(lesson_id=lessons[1].id, exercise_type=ExerciseType.mcq, question="What is x?", answer="1")
    db.add(ex); db.commit()
    return lessons, ex


def test_seed_tags_lessons_and_exercises_and_is_idempotent(db_session, taxonomy):
    lessons, ex = _python_basics(db_session)

    first = seed(db_session, taxonomy)
    python = db_session.query(SkillNode).filter(SkillNode.slug == "python",
                                                SkillNode.framework_id.is_(None)).one()
    assert python.status == "active" and python.level == "foundation"
    assert "oop" not in (python.aliases or [])
    assert "python fundamentals" in python.aliases
    tagged = {row.content_item_id for row in
              db_session.query(ContentItemSkill).filter(ContentItemSkill.skill_id == python.id)}
    assert {l.id for l in lessons} <= tagged
    db_session.refresh(ex)
    assert ex.skill_id == python.id
    assert first.coverage["python"][0] >= 2

    planned = db_session.query(SkillNode).filter(SkillNode.slug == "git").one()
    assert planned.status == "planned"

    nodes_before = db_session.query(SkillNode).count()
    second = seed(db_session, taxonomy)
    assert not second.changed
    assert db_session.query(SkillNode).count() == nodes_before


def test_seed_never_overwrites_an_exercise_skill(db_session, taxonomy):
    lessons, ex = _python_basics(db_session)
    other = SkillNode(framework_id=None, name="Hand Tagged", slug=f"hand-{uuid.uuid4().hex[:6]}")
    db_session.add(other); db_session.commit()
    ex.skill_id = other.id
    db_session.commit()
    seed(db_session, taxonomy)
    db_session.refresh(ex)
    assert ex.skill_id == other.id


def _error_handling_logging(db):
    """The real Advanced FastAPI path/lesson slugs, with one exercise of each kind."""
    tech = db.query(Technology).filter(Technology.slug == "python").first()
    if tech is None:
        tech = Technology(name="Python", slug="python")
        db.add(tech); db.flush()
    dom = Domain(technology_id=tech.id, name="Web", slug=f"web-{uuid.uuid4().hex[:6]}", kind="specialization")
    db.add(dom); db.flush()
    fw = Framework(domain_id=dom.id, name="Advanced FastAPI", slug="advanced-fastapi-production-patterns")
    db.add(fw); db.flush()
    item = ContentItem(framework_id=fw.id, title="Error Handling & Logging", slug="error-handling-logging",
                       order_index=0, status=ContentStatus.published)
    db.add(item); db.flush()
    questions = {
        "handler": "Which decorator is used to create a custom exception handler in FastAPI?",
        "logging": "Which method should be used to transition from print statements to structured logging?",
        "server_logs": "What should be included in the server logs when an internal error occurs?",
        "admin": "What key elements should be included in a consistent JSON error shape?",
    }
    exs = {}
    for key, q in questions.items():
        ex = Exercise(lesson_id=item.id, exercise_type=ExerciseType.mcq, question=q, answer="a")
        db.add(ex); exs[key] = ex
    db.commit()
    return exs


def test_owner_split_tags_a_multi_skill_lesson_and_keeps_admin_tags(db_session, taxonomy):
    exs = _error_handling_logging(db_session)
    hand = SkillNode(framework_id=None, name="Hand Tagged", slug=f"hand-{uuid.uuid4().hex[:6]}")
    db_session.add(hand); db_session.commit()
    exs["admin"].skill_id = hand.id
    db_session.commit()

    seed(db_session, taxonomy)
    node = {s: db_session.query(SkillNode).filter(SkillNode.slug == s, SkillNode.framework_id.is_(None)).one().id
            for s in ("error-handling", "fastapi")}
    for ex in exs.values():
        db_session.refresh(ex)
    assert exs["handler"].skill_id == node["error-handling"]
    assert exs["server_logs"].skill_id == node["error-handling"]   # "logs" on an error: failure semantics
    assert exs["logging"].skill_id == node["fastapi"]
    assert exs["admin"].skill_id == hand.id                         # never overwritten
    assert not seed(db_session, taxonomy).changed


def test_seed_keeps_a_ratified_name(db_session, taxonomy):
    seed(db_session, taxonomy)
    node = db_session.query(SkillNode).filter(SkillNode.slug == "effect-synchronization").one()
    assert node.name == "Effect Synchronization"           # never renamed to JD vocabulary
    assert "react hooks" in node.aliases                     # JD vocabulary arrives as an alias


# ---------------------------------------------------------------- aliases reach the matcher

def _skill(db, name, aliases):
    node = SkillNode(framework_id=None, name=name, slug=f"s-{uuid.uuid4().hex[:8]}", aliases=aliases)
    db.add(node); db.commit()
    return node


def test_basic_engine_maps_a_requirement_by_alias(db_session):
    oop = _skill(db_session, "Object-Oriented Programming", ["oop", "oops"])
    policy = BasicRoadmapPolicy()
    assert policy.map_skill([oop], "OOP", []) is oop
    reqs = policy.extract_requirements(db_session, "Strong Python and OOPs concepts required.")
    assert any(r.mapped_skill_id == oop.id and "oops" in [t.lower() for t in r.source_terms] for r in reqs)


def test_basic_engine_without_aliases_is_unchanged(db_session):
    plain = _skill(db_session, "Kubernetes Ops", None)
    assert BasicRoadmapPolicy().map_skill([plain], "Kubernetes Ops", []) is plain
    assert BasicRoadmapPolicy().map_skill([plain], "k8s", []) is None
