# Praxis924 — the canonical pool carries skills and tags (fix-first-learner-onboarding group 2).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Audit F2: an instance built from the pool had an EMPTY skill graph, because the pool moved
lessons and exercises but no skills, edges or tags. Pinned here:

  * export → import into an EMPTY database keeps the skills, edges, lesson tags and exercise tags;
  * an unknown slug is reported (`unknown_skills`) and the import still succeeds;
  * import never rewrites an existing skill node, never removes a tag, never clears an exercise tag;
  * re-exporting a second domain MERGES into the technology's skills.json;
  * tags are not content: adding them shows no drift in the content hash;
  * the validator catches undefined slugs, a missing skills.json, bad schema and cycles.
"""
import json
import os

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.domains.curriculum.models.content import (
    ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, LessonSection, SectionType, Technology,
)
from app.domains.curriculum.services import pool_skills
from app.domains.curriculum.services.content_hash import canonical_lesson_hash
from app.domains.curriculum.services.content_serialization import serialize_db_lesson
from app.domains.learning.models.skill import ContentItemSkill, SkillEdge, SkillNode
from app.scripts import export_content_pool as export_mod
from app.scripts.import_content_pool import import_content_pool

TECH, DOM, DOM2 = "pytech", "core", "web"


def _engine_session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    return engine, sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture
def source_db(monkeypatch):
    engine, factory = _engine_session()
    monkeypatch.setattr(export_mod, "SessionLocal", factory)
    s = factory()
    yield s
    s.close()
    engine.dispose()


@pytest.fixture
def target_db():
    engine, factory = _engine_session()
    s = factory()
    yield s
    s.close()
    engine.dispose()


def _skill(db, slug, name, **kw):
    n = SkillNode(framework_id=None, slug=slug, name=name, source="admin", **kw)
    db.add(n)
    db.flush()
    return n


def _authoring_world(db, dom=DOM, lesson="variables", tags=("variables",), ex_skill="variables"):
    tech = db.query(Technology).filter_by(slug=TECH).first()
    if tech is None:
        tech = Technology(slug=TECH, name="PyTech")
        db.add(tech)
        db.flush()
    d = Domain(technology_id=tech.id, slug=dom, name=dom.title(), kind="core")
    db.add(d)
    db.flush()
    fw = Framework(domain_id=d.id, slug=f"{dom}-basics", name="Basics")
    db.add(fw)
    db.flush()
    item = ContentItem(framework_id=fw.id, slug=lesson, title=lesson.title(), topic="t",
                       status=ContentStatus.published, order_index=0, raw_content="objective: x")
    db.add(item)
    db.flush()
    db.add(LessonSection(lesson_id=item.id, section_type=SectionType.main_explanation, content="c", order_index=0))
    ids = {n.slug: n.id for n in db.query(SkillNode).all()}
    db.add(Exercise(lesson_id=item.id, slot_key="mcq.std.00", exercise_type=ExerciseType.mcq,
                    question="q", options='["a","b"]', answer="a", order_index=0,
                    skill_id=ids.get(ex_skill) if ex_skill else None))
    db.add(Exercise(lesson_id=item.id, slot_key="mcq.std.01", exercise_type=ExerciseType.mcq,
                    question="q2", options='["a","b"]', answer="b", order_index=1, skill_id=None))
    for t in tags:
        db.add(ContentItemSkill(content_item_id=item.id, skill_id=ids[t]))
    db.commit()
    return item


@pytest.fixture
def authored(source_db):
    basics = _skill(source_db, "python-basics", "Python Basics", aliases=["py basics"], status="active")
    var = _skill(source_db, "variables", "Variables", level="basic")
    _skill(source_db, "unused-skill", "Unused")
    source_db.add(SkillEdge(skill_id=var.id, prerequisite_id=basics.id))
    source_db.commit()
    _authoring_world(source_db)
    return source_db


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# ── 2.1 export ───────────────────────────────────────────────────────────────

def test_export_writes_tags_and_the_used_taxonomy(authored, tmp_path):
    export_mod.export(TECH, DOM, str(tmp_path))
    lessons = _read(tmp_path / TECH / DOM / "lessons.json")
    assert lessons[f"{DOM}-basics"][0]["skills"] == ["variables"]
    exs = _read(tmp_path / TECH / DOM / "exercises.json")[f"{DOM}-basics"]["variables"]
    assert [e["skill"] for e in exs] == ["variables", None]

    doc = _read(tmp_path / TECH / "skills.json")
    # The used skill AND its prerequisite; never an unrelated one.
    assert [s["slug"] for s in doc["skills"]] == ["python-basics", "variables"]
    assert doc["edges"] == [{"skill": "variables", "prerequisite": "python-basics"}]
    assert doc["skills"][0]["aliases"] == ["py basics"]


def test_reexport_is_byte_identical(authored, tmp_path):
    export_mod.export(TECH, DOM, str(tmp_path))
    first = (tmp_path / TECH / "skills.json").read_bytes()
    export_mod.export(TECH, DOM, str(tmp_path))
    assert (tmp_path / TECH / "skills.json").read_bytes() == first


def test_second_domain_merges_into_skills_json(authored, tmp_path):
    _skill(authored, "http", "HTTP")
    authored.commit()
    _authoring_world(authored, dom=DOM2, lesson="requests", tags=("http",), ex_skill="http")
    export_mod.export(TECH, DOM, str(tmp_path))
    export_mod.export(TECH, DOM2, str(tmp_path))
    slugs = [s["slug"] for s in _read(tmp_path / TECH / "skills.json")["skills"]]
    assert slugs == ["http", "python-basics", "variables"]


def test_tags_are_not_content(authored):
    item = authored.query(ContentItem).filter_by(slug="variables").first()
    ld, secs, exs = serialize_db_lesson(authored, item)
    with_tags = canonical_lesson_hash(ld, secs, exs)
    ld = {k: v for k, v in ld.items() if k != "skills"}
    exs = [{k: v for k, v in e.items() if k != "skill"} for e in exs]
    assert canonical_lesson_hash(ld, secs, exs) == with_tags


# ── 2.2 import ───────────────────────────────────────────────────────────────

def test_export_then_import_into_an_empty_db_keeps_skills_and_tags(authored, target_db, tmp_path):
    export_mod.export(TECH, DOM, str(tmp_path))
    counts = import_content_pool(target_db, str(tmp_path / TECH / DOM), status="draft")

    assert counts["skills_created"] == 2 and counts["edges_added"] == 1
    assert counts["lesson_tags_added"] == 1 and counts["exercise_tags_set"] == 1
    assert counts["unknown_skills"] == {}

    nodes = {n.slug: n for n in target_db.query(SkillNode).all()}
    assert set(nodes) == {"python-basics", "variables"}
    assert nodes["python-basics"].aliases == ["py basics"] and nodes["variables"].level == "basic"
    edge = target_db.query(SkillEdge).one()
    assert (edge.skill_id, edge.prerequisite_id) == (nodes["variables"].id, nodes["python-basics"].id)
    item = target_db.query(ContentItem).filter_by(slug="variables").one()
    tags = target_db.query(ContentItemSkill).filter_by(content_item_id=item.id).all()
    assert [t.skill_id for t in tags] == [nodes["variables"].id]
    exs = {e.slot_key: e.skill_id for e in target_db.query(Exercise).filter_by(lesson_id=item.id)}
    assert exs == {"mcq.std.00": nodes["variables"].id, "mcq.std.01": None}


def test_import_twice_changes_nothing(authored, target_db, tmp_path):
    export_mod.export(TECH, DOM, str(tmp_path))
    import_content_pool(target_db, str(tmp_path / TECH / DOM), status="draft")
    again = import_content_pool(target_db, str(tmp_path / TECH / DOM), status="draft")
    assert (again["skills_created"], again["edges_added"], again["lesson_tags_added"],
            again["exercise_tags_set"]) == (0, 0, 0, 0)


def test_unknown_slug_is_reported_and_the_import_succeeds(authored, target_db, tmp_path):
    export_mod.export(TECH, DOM, str(tmp_path))
    lessons_path = tmp_path / TECH / DOM / "lessons.json"
    lessons = _read(lessons_path)
    lessons[f"{DOM}-basics"][0]["skills"].append("no-such-skill")
    lessons_path.write_text(json.dumps(lessons), encoding="utf-8")

    counts = import_content_pool(target_db, str(tmp_path / TECH / DOM), status="draft")
    assert counts["lessons"] == 1
    assert counts["unknown_skills"] == {"no-such-skill": [f"{DOM}-basics/variables"]}
    assert counts["lesson_tags_added"] == 1   # the known tag still lands


def test_import_never_rewrites_a_node_or_removes_tags(authored, target_db, tmp_path):
    export_mod.export(TECH, DOM, str(tmp_path))
    # The target already has "variables" under another name, plus its own extra tag.
    mine = _skill(target_db, "variables", "Variables (approved name)")
    extra = _skill(target_db, "extra", "Extra")
    target_db.commit()
    import_content_pool(target_db, str(tmp_path / TECH / DOM), status="draft")
    item = target_db.query(ContentItem).filter_by(slug="variables").one()
    target_db.add(ContentItemSkill(content_item_id=item.id, skill_id=extra.id))
    ex = target_db.query(Exercise).filter_by(lesson_id=item.id, slot_key="mcq.std.01").one()
    ex.skill_id = extra.id
    target_db.commit()

    import_content_pool(target_db, str(tmp_path / TECH / DOM), status="draft")
    target_db.refresh(mine)
    assert mine.name == "Variables (approved name)"
    tagged = {t.skill_id for t in target_db.query(ContentItemSkill).filter_by(content_item_id=item.id)}
    assert tagged == {mine.id, extra.id}
    target_db.refresh(ex)
    assert ex.skill_id == extra.id, "a pool null must never clear a database tag"


def test_old_pool_without_skills_still_imports(target_db, tmp_path):
    base = tmp_path / TECH / DOM
    base.mkdir(parents=True)
    (base / "manifest.json").write_text(json.dumps({"schema_version": 2,
        "technology": {"slug": TECH, "name": "T"}, "domain": {"slug": DOM, "name": "D", "kind": "core"}}))
    (base / "learning-paths.json").write_text(json.dumps({"paths": [{"slug": "p", "name": "P"}]}))
    (base / "lessons.json").write_text(json.dumps({"p": [{"slug": "l", "title": "L", "level": "basic"}]}))
    (base / "sections.json").write_text(json.dumps({"p": {"l": []}}))
    (base / "exercises.json").write_text(json.dumps({"p": {"l": []}}))
    counts = import_content_pool(target_db, str(base), status="draft")
    assert counts["lessons"] == 1 and counts["skills_created"] == 0 and counts["unknown_skills"] == {}


# ── 2.3 validation ───────────────────────────────────────────────────────────

def test_exported_pool_validates_clean(authored, tmp_path):
    export_mod.export(TECH, DOM, str(tmp_path))
    assert pool_skills.validate_pool(str(tmp_path)) == []


def test_validator_catches_undefined_slug_and_missing_file(authored, tmp_path):
    export_mod.export(TECH, DOM, str(tmp_path))
    ex_path = tmp_path / TECH / DOM / "exercises.json"
    exs = _read(ex_path)
    exs[f"{DOM}-basics"]["variables"][1]["skill"] = "ghost"
    ex_path.write_text(json.dumps(exs), encoding="utf-8")
    problems = pool_skills.validate_pool(str(tmp_path))
    assert any("unknown skill 'ghost'" in p for p in problems)

    os.remove(tmp_path / TECH / "skills.json")
    problems = pool_skills.validate_pool(str(tmp_path))
    assert any("has no skills.json" in p for p in problems)


@pytest.mark.parametrize("doc,expected", [
    ({"schema_version": 9, "skills": [], "edges": []}, "schema_version"),
    ({"schema_version": 1, "skills": [{"slug": "a", "name": "A"}, {"slug": "a", "name": "A"}]}, "duplicate"),
    ({"schema_version": 1, "skills": [{"slug": "a"}]}, "has no name"),
    ({"schema_version": 1, "skills": [{"slug": "a", "name": "A", "status": "maybe"}]}, "invalid status"),
    ({"schema_version": 1, "skills": [{"slug": "a", "name": "A"}],
      "edges": [{"skill": "a", "prerequisite": "zz"}]}, "not in the list"),
    ({"schema_version": 1, "skills": [{"slug": "a", "name": "A"}, {"slug": "b", "name": "B"}],
      "edges": [{"skill": "a", "prerequisite": "b"}, {"skill": "b", "prerequisite": "a"}]}, "cycle"),
])
def test_validator_checks_the_skills_schema(tmp_path, doc, expected):
    (tmp_path / TECH).mkdir()
    (tmp_path / TECH / "skills.json").write_text(json.dumps(doc), encoding="utf-8")
    problems = pool_skills.validate_pool(str(tmp_path))
    assert any(expected in p for p in problems), problems
