# Praxis924 — harden-forward-content-promotion, §1: pushing/pulling MULTIPLE lessons in one
# call behaves exactly like the single-lesson case already proven in test_content_sync.py.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Every existing apply_push/apply_pull test in test_content_sync.py selects exactly ONE lesson.
# These tests close that gap: multiple lessons (new + regenerated, in one call) must all land
# correctly, and any non-selected lesson in the same scope must stay completely untouched.

import json
import os

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, GenerationStatus, LessonLevel, LessonSection, SectionType, Technology
from app.domains.curriculum.services import content_sync
from app.domains.curriculum.services.content_serialization import serialize_db_lesson

TECH, DOM, PATH = "t-multi", "d-multi", "p1"


def _add_lesson(db, fw, slug, order, content=None):
    item = ContentItem(
        framework_id=fw.id, title=slug.title(), slug=slug, topic="topic",
        level=LessonLevel.basic, order_index=order, content_format="text",
        raw_content=f"path: P1\nlesson: {slug}\ntopic: topic\nobjective: obj {slug}\nexclusions: a, b",
        status=ContentStatus.draft, generation_status=GenerationStatus.generated,
    )
    db.add(item)
    db.flush()
    db.add(LessonSection(lesson_id=item.id, section_type=SectionType.main_explanation,
                         order_index=0, content=content or f"content {slug}", score=8, rounds=0))
    db.add(Exercise(lesson_id=item.id, slot_key="mcq.std.01", exercise_type=ExerciseType.mcq,
                    order_index=0, question=f"q {slug}", options=json.dumps(["a", "b"]),
                    answer="a", solution="because"))
    db.flush()
    return item


def _seed(db, lessons=("l1", "l2")):
    tech = Technology(name="T", slug=TECH)
    db.add(tech)
    db.flush()
    dom = Domain(technology_id=tech.id, name="D", slug=DOM, kind="core")
    db.add(dom)
    db.flush()
    fw = Framework(domain_id=dom.id, name="P1", slug=PATH, order_index=0)
    db.add(fw)
    db.flush()
    for i, ls in enumerate(lessons):
        _add_lesson(db, fw, ls, i)
    db.commit()
    return fw


def _write_pool(tmp, db, fw, lesson_slugs):
    base = os.path.join(tmp, TECH, DOM)
    os.makedirs(base, exist_ok=True)
    lessons_by_path, sections, exercises = {fw.slug: []}, {fw.slug: {}}, {fw.slug: {}}
    for ls in lesson_slugs:
        lesson = db.query(ContentItem).filter(
            ContentItem.slug == ls, ContentItem.framework_id == fw.id).first()
        ld, secs, exs = serialize_db_lesson(db, lesson)
        lessons_by_path[fw.slug].append(ld)
        sections[fw.slug][ls] = secs
        exercises[fw.slug][ls] = exs

    def dump(name, data):
        with open(os.path.join(base, name), "w", encoding="utf-8") as f:
            json.dump(data, f)

    dump("manifest.json", {"schema_version": 2,
                           "technology": {"slug": TECH, "name": "T"},
                           "domain": {"slug": DOM, "name": "D", "kind": "core"}, "counts": {}})
    dump("learning-paths.json", {"paths": [{"slug": fw.slug, "name": fw.name,
         "learning_level": getattr(fw.learning_level, "value", fw.learning_level)}]})
    dump("lessons.json", lessons_by_path)
    dump("sections.json", sections)
    dump("exercises.json", exercises)


# ── 1.2: two new (db_ahead) lessons pushed together ─────────────────────────────────────────

def test_two_new_lessons_pushed_together_both_land(db_session, tmp_path):
    fw = _seed(db_session)                                     # l1, l2 already in DB
    _write_pool(str(tmp_path), db_session, fw, ["l1", "l2"])    # pool has l1, l2 (in_sync)
    _add_lesson(db_session, fw, "l3", 2)                        # db_ahead
    _add_lesson(db_session, fw, "l4", 3)                        # db_ahead
    _add_lesson(db_session, fw, "l5", 4)                        # NOT selected — must stay db_ahead
    db_session.commit()

    res = content_sync.apply_push(
        db_session, f"{TECH}/{DOM}", [f"{PATH}/l3", f"{PATH}/l4"], pool_dir=str(tmp_path))
    assert res["ok"] and res["verification"]["verified"]
    assert res["verification"]["artifacts_verified"] == 2

    d = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert not any(a["slug"] in ("l3", "l4") for a in d["artifacts"]), "both pushed lessons must be in_sync"
    assert any(a["slug"] == "l5" and a["state"] == "db_ahead" for a in d["artifacts"]), (
        "a non-selected db_ahead lesson in the same scope must be completely untouched"
    )


# ── 1.3: one new + one changed-existing (diverged) pushed together ──────────────────────────

def test_new_lesson_and_changed_existing_lesson_pushed_together(db_session, tmp_path):
    fw = _seed(db_session)
    _write_pool(str(tmp_path), db_session, fw, ["l1", "l2"])
    _add_lesson(db_session, fw, "l6", 2)                        # new -> db_ahead

    l1 = db_session.query(ContentItem).filter(
        ContentItem.slug == "l1", ContentItem.framework_id == fw.id).first()
    sec = db_session.query(LessonSection).filter(LessonSection.lesson_id == l1.id).first()
    sec.content = "REGENERATED CONTENT"                          # existing -> diverged
    db_session.commit()

    d_before = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert {a["slug"] for a in d_before["artifacts"]} == {"l6", "l1"}
    assert next(a for a in d_before["artifacts"] if a["slug"] == "l1")["state"] == "diverged"
    assert next(a for a in d_before["artifacts"] if a["slug"] == "l6")["state"] == "db_ahead"

    res = content_sync.apply_push(
        db_session, f"{TECH}/{DOM}", [f"{PATH}/l6", f"{PATH}/l1"], pool_dir=str(tmp_path))
    assert res["ok"] and res["verification"]["verified"]

    # l1's pool entry must be REPLACED, not duplicated.
    with open(os.path.join(str(tmp_path), TECH, DOM, "lessons.json"), encoding="utf-8") as f:
        lessons = json.load(f)
    l1_entries = [x for x in lessons[PATH] if x["slug"] == "l1"]
    assert len(l1_entries) == 1, "regenerating an existing lesson must replace its pool entry, never duplicate it"

    with open(os.path.join(str(tmp_path), TECH, DOM, "sections.json"), encoding="utf-8") as f:
        sections = json.load(f)
    assert any(s["content"] == "REGENERATED CONTENT" for s in sections[PATH]["l1"])

    d_after = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert d_after["artifacts"] == []


# ── 1.4: pulling multiple lessons in one call ────────────────────────────────────────────────

def test_two_lessons_pulled_together_both_land_others_untouched(db_session, tmp_path):
    fw = _seed(db_session)
    _add_lesson(db_session, fw, "l7", 2)
    _add_lesson(db_session, fw, "l8", 3)
    _add_lesson(db_session, fw, "l9", 4)
    db_session.commit()
    _write_pool(str(tmp_path), db_session, fw, ["l1", "l2", "l7", "l8", "l9"])
    for slug in ("l7", "l8", "l9"):                              # remove from DB -> pool_ahead
        db_session.delete(db_session.query(ContentItem).filter(
            ContentItem.slug == slug, ContentItem.framework_id == fw.id).first())
    db_session.commit()

    res = content_sync.apply_pull(
        db_session, f"{TECH}/{DOM}", [f"{PATH}/l7", f"{PATH}/l8"], pool_dir=str(tmp_path))
    assert res["ok"] and res["verification"]["verified"]
    assert res["verification"]["artifacts_verified"] == 2

    for slug in ("l7", "l8"):
        assert db_session.query(ContentItem).filter(
            ContentItem.slug == slug, ContentItem.framework_id == fw.id).first() is not None

    d = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert not any(a["slug"] in ("l7", "l8") for a in d["artifacts"])
    assert any(a["slug"] == "l9" and a["state"] == "pool_ahead" for a in d["artifacts"]), (
        "a non-selected pool_ahead lesson in the same scope must be completely untouched"
    )
