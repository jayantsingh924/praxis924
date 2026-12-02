# Praxis924 — P1: admin-authored exercises survive regeneration untouched (9.5).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# 9.3 (deterministic validators reject duplicate/near-duplicate/unparseable options) is
# already extensively covered — 32 tests in test_exercise_validators.py (29 pre-existing +
# 3 added for 2.4 in this same pass). Nothing new needed there; re-run only, not duplicated.
#
# 9.4 (P2, review_exercises answer-correctness audit) needs a real or mocked LLM call to
# exercise meaningfully beyond what test_exercise_review.py already covers — lower priority,
# documented as already-adequately-covered by existing test_exercise_review.py rather than
# duplicated here.

import json
import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, GenerationStatus, LessonLevel, Technology
from app.domains.curriculum.workflows import generation_workflow as gw
from app.domains.curriculum.services.exercise_planner import exercise_planner


@pytest.fixture
def workflow_db(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    monkeypatch.setattr(gw, "SessionLocal", factory)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _seed_lesson(db) -> ContentItem:
    sfx = uuid.uuid4().hex[:8]
    tech = Technology(name="AdminExT", slug=f"admin-ex-tech-{sfx}")
    db.add(tech)
    db.flush()
    dom = Domain(technology_id=tech.id, name="AdminExD", slug=f"admin-ex-dom-{sfx}", kind="core")
    db.add(dom)
    db.flush()
    fw = Framework(domain_id=dom.id, name="AdminExP", slug=f"admin-ex-path-{sfx}", order_index=0)
    db.add(fw)
    db.commit()
    lesson = ContentItem(
        framework_id=fw.id, title="Admin Ex Lesson", slug=f"admin-ex-lesson-{sfx}",
        status=ContentStatus.draft, generation_status=GenerationStatus.generated,
    )
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson


def _plan_slot_dicts(target_count=10):
    meta = exercise_planner.validate_metadata({
        "lesson_type": "programming", "difficulty": "beginner",
        "learning_objectives": ["LO1", "LO2", "LO3"], "skills": ["coding"],
    })
    slots = exercise_planner.plan_exercises(meta, target_count=target_count)
    return [
        {"slot_key": s.slot_key, "kind": s.exercise_type.value, "kind_label": s.kind_label,
         "objective": s.objective}
        for s in slots
    ]


def test_admin_authored_exercise_survives_a_full_regeneration_untouched(workflow_db):
    db = workflow_db
    lesson = _seed_lesson(db)

    admin_ex = Exercise(
        lesson_id=lesson.id, slot_key=None, exercise_type=ExerciseType.mcq, order_index=999,
        question="Hand-written admin question — never touch this",
        options=json.dumps(["a", "b"]), answer="a", solution="because",
    )
    db.add(admin_ex)
    db.commit()
    admin_ex_id = admin_ex.id

    slots = _plan_slot_dicts()
    slot_results = [
        (s, [{"question": f"Generated {s['slot_key']}?", "options": ["a", "b", "c", "d"],
              "answer": "a", "solution": "because"}])
        for s in slots
    ]
    gw._persist_exercises_step(str(lesson.id), lesson.title, slot_results)

    db.expire_all()
    survivor = db.query(Exercise).filter(Exercise.id == admin_ex_id).first()
    assert survivor is not None, "regeneration must never delete an admin-authored exercise"
    assert survivor.question == "Hand-written admin question — never touch this"
    assert survivor.slot_key is None

    # And the 10 planned slots were persisted alongside it, untouched by its presence.
    planned = db.query(Exercise).filter(Exercise.lesson_id == lesson.id,
                                         Exercise.slot_key.isnot(None)).all()
    assert len(planned) == 10
    assert db.query(Exercise).filter(Exercise.lesson_id == lesson.id).count() == 11


def test_admin_authored_exercise_survives_even_a_second_regeneration(workflow_db):
    """Confirms the guarantee holds across repeated regenerations, not just the first one
    after the admin adds their exercise."""
    db = workflow_db
    lesson = _seed_lesson(db)
    admin_ex = Exercise(
        lesson_id=lesson.id, slot_key=None, exercise_type=ExerciseType.mcq, order_index=999,
        question="Still here after two regenerations", options=json.dumps(["a", "b"]),
        answer="a", solution="because",
    )
    db.add(admin_ex)
    db.commit()
    admin_ex_id = admin_ex.id

    slots = _plan_slot_dicts()
    for round_label in ("First", "Second"):
        slot_results = [
            (s, [{"question": f"{round_label} {s['slot_key']}?", "options": ["a", "b", "c", "d"],
                  "answer": "a", "solution": "because"}])
            for s in slots
        ]
        gw._persist_exercises_step(str(lesson.id), lesson.title, slot_results)

    db.expire_all()
    survivor = db.query(Exercise).filter(Exercise.id == admin_ex_id).first()
    assert survivor is not None
    assert survivor.question == "Still here after two regenerations"
