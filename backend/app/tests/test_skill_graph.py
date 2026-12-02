# Praxis924 — Mentor OS skill graph contract tests (Phase 0, ADR 0018 / Spec 1).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Guards the load-bearing Phase-0 invariants:
  * DAG integrity — self-loops and cycle-closing prerequisites are rejected (ADR 0018 §8).
  * Admin protection — `source='admin'` nodes survive an AI upsert (ADR 0018 §6; mirrors slot_key).
  * `exercises.skill_id` is nullable + tolerated as NULL (Constitution D22).
"""
import uuid

import pytest

from app.domains.curriculum.models.content import Technology, Domain, Framework, ContentItem, Exercise, ExerciseType
from app.core.exceptions import ValidationError
from app.domains.learning.repositories.skill_repository import skill_repository as repo


def _sfx():
    return uuid.uuid4().hex[:8]


def _framework(db):
    sfx = _sfx()
    tech = Technology(name=f"JS-{sfx}", slug=f"js-{sfx}")
    db.add(tech); db.commit(); db.refresh(tech)
    dom = Domain(technology_id=tech.id, name=f"Web-{sfx}", slug=f"web-{sfx}", kind="specialization")
    db.add(dom); db.commit(); db.refresh(dom)
    fw = Framework(domain_id=dom.id, name=f"React-{sfx}", slug=f"react-{sfx}")
    db.add(fw); db.commit(); db.refresh(fw)
    return fw


def _node(db, fw, slug, name=None, source="ai"):
    return repo.create_skill_node(
        db, framework_id=fw.id, name=name or slug.title(), slug=slug, source=source,
    )


def _lesson(db, fw):
    ci = ContentItem(framework_id=fw.id, title=f"Lesson-{_sfx()}", slug=f"lesson-{_sfx()}")
    db.add(ci); db.commit(); db.refresh(ci)
    return ci


# --- nodes ------------------------------------------------------------------

def test_create_and_get_skill_node(db_session):
    fw = _framework(db_session)
    node = _node(db_session, fw, "dependency-injection", "Dependency Injection")
    got = repo.get_by_slug(db_session, fw.id, "dependency-injection")
    assert got is not None and got.id == node.id
    assert got.source == "ai"
    assert [n.id for n in repo.list_for_framework(db_session, fw.id)] == [node.id]


# --- DAG integrity ----------------------------------------------------------

def test_prerequisite_edge_and_lookup(db_session):
    fw = _framework(db_session)
    a = _node(db_session, fw, "async")
    b = _node(db_session, fw, "functions")
    repo.add_prerequisite(db_session, skill_id=a.id, prerequisite_id=b.id)  # async requires functions
    prereqs = repo.get_prerequisites(db_session, a.id)
    assert [n.id for n in prereqs] == [b.id]


def test_self_loop_rejected(db_session):
    fw = _framework(db_session)
    a = _node(db_session, fw, "loops")
    with pytest.raises(ValidationError):
        repo.add_prerequisite(db_session, skill_id=a.id, prerequisite_id=a.id)


def test_cycle_rejected(db_session):
    fw = _framework(db_session)
    a = _node(db_session, fw, "a")
    b = _node(db_session, fw, "b")
    c = _node(db_session, fw, "c")
    repo.add_prerequisite(db_session, skill_id=a.id, prerequisite_id=b.id)  # A requires B
    repo.add_prerequisite(db_session, skill_id=b.id, prerequisite_id=c.id)  # B requires C
    # C requires A would close A -> B -> C -> A.
    with pytest.raises(ValidationError):
        repo.add_prerequisite(db_session, skill_id=c.id, prerequisite_id=a.id)


def test_duplicate_edge_is_idempotent(db_session):
    fw = _framework(db_session)
    a = _node(db_session, fw, "a")
    b = _node(db_session, fw, "b")
    e1 = repo.add_prerequisite(db_session, skill_id=a.id, prerequisite_id=b.id)
    e2 = repo.add_prerequisite(db_session, skill_id=a.id, prerequisite_id=b.id)
    assert e1.id == e2.id


# --- admin protection (mirrors the slot_key contract) -----------------------

def test_admin_node_survives_ai_upsert(db_session):
    fw = _framework(db_session)
    _node(db_session, fw, "rest-apis", name="Human-authored REST APIs", source="admin")
    # An AI regeneration pass hits the same slug with different values.
    result = repo.upsert_ai_skill_node(
        db_session, framework_id=fw.id, name="AI REST APIs", slug="rest-apis", description="ai text",
    )
    assert result.source == "admin"
    assert result.name == "Human-authored REST APIs"   # untouched
    assert result.description is None


def test_ai_node_is_updated_by_ai_upsert(db_session):
    fw = _framework(db_session)
    _node(db_session, fw, "hooks", name="Hooks v1", source="ai")
    result = repo.upsert_ai_skill_node(db_session, framework_id=fw.id, name="Hooks v2", slug="hooks")
    assert result.source == "ai"
    assert result.name == "Hooks v2"


# --- exercises.skill_id: nullable + tolerated -------------------------------

def test_exercise_skill_id_nullable_and_settable(db_session):
    fw = _framework(db_session)
    lesson = _lesson(db_session, fw)
    ex = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question="Q?")
    db_session.add(ex); db_session.commit(); db_session.refresh(ex)
    assert ex.skill_id is None   # untagged by default — never guessed (D22)

    node = _node(db_session, fw, "state-management")
    repo.set_exercise_skill(db_session, ex, node.id)
    assert ex.skill_id == node.id

    repo.set_exercise_skill(db_session, ex, None)   # clearing back to NULL is a first-class value
    assert ex.skill_id is None


# --- lesson <-> skill tagging ----------------------------------------------

def test_tag_lesson_skill_idempotent(db_session):
    fw = _framework(db_session)
    lesson = _lesson(db_session, fw)
    node = _node(db_session, fw, "jsx")
    repo.tag_lesson_skill(db_session, content_item_id=lesson.id, skill_id=node.id)
    repo.tag_lesson_skill(db_session, content_item_id=lesson.id, skill_id=node.id)
    from app.domains.learning.models.skill import ContentItemSkill
    rows = (
        db_session.query(ContentItemSkill)
        .filter(ContentItemSkill.content_item_id == lesson.id)
        .all()
    )
    assert len(rows) == 1
