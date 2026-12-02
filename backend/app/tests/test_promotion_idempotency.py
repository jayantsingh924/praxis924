# Praxis924 — harden-forward-content-promotion, §3: repeated push/pull idempotency.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Previously assumed from serialize_db_lesson's determinism, never actually asserted.

import json
import os

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, GenerationStatus, LessonLevel, LessonRevision, LessonSection, SectionType, Technology
from app.domains.curriculum.services import content_sync
from app.domains.curriculum.services.content_serialization import serialize_db_lesson

TECH, DOM, PATH = "t-idem", "d-idem", "p1"
POOL_FILES = ("manifest.json", "learning-paths.json", "lessons.json", "sections.json", "exercises.json")


def _seed(db):
    tech = Technology(name="T", slug=TECH)
    db.add(tech)
    db.flush()
    dom = Domain(technology_id=tech.id, name="D", slug=DOM, kind="core")
    db.add(dom)
    db.flush()
    fw = Framework(domain_id=dom.id, name="P1", slug=PATH, order_index=0)
    db.add(fw)
    db.flush()
    lesson = ContentItem(
        framework_id=fw.id, title="L1", slug="l1", topic="topic",
        level=LessonLevel.basic, order_index=0, content_format="text",
        raw_content="path: P1\nlesson: l1\ntopic: topic\nobjective: obj\nexclusions: ",
        status=ContentStatus.draft, generation_status=GenerationStatus.generated,
    )
    db.add(lesson)
    db.flush()
    db.add(LessonSection(lesson_id=lesson.id, section_type=SectionType.main_explanation,
                         order_index=0, content="content l1", score=8, rounds=0))
    db.add(Exercise(lesson_id=lesson.id, slot_key="mcq.std.01", exercise_type=ExerciseType.mcq,
                    order_index=0, question="q l1", options=json.dumps(["a", "b"]),
                    answer="a", solution="because"))
    db.commit()
    return fw, lesson


def _write_pool(tmp, db, fw, lesson):
    base = os.path.join(tmp, TECH, DOM)
    os.makedirs(base, exist_ok=True)
    ld, secs, exs = serialize_db_lesson(db, lesson)

    def dump(name, data):
        with open(os.path.join(base, name), "w", encoding="utf-8") as f:
            json.dump(data, f)

    dump("manifest.json", {"schema_version": 2,
                           "technology": {"slug": TECH, "name": "T"},
                           "domain": {"slug": DOM, "name": "D", "kind": "core"}, "counts": {}})
    dump("learning-paths.json", {"paths": [{"slug": fw.slug, "name": fw.name,
         "learning_level": getattr(fw.learning_level, "value", fw.learning_level)}]})
    dump("lessons.json", {fw.slug: [ld]})
    dump("sections.json", {fw.slug: {lesson.slug: secs}})
    dump("exercises.json", {fw.slug: {lesson.slug: exs}})


def _read_files(base):
    out = {}
    for name in POOL_FILES:
        with open(os.path.join(base, name), "rb") as f:
            out[name] = f.read()
    return out


# ── 3.2: repeated push is byte-identical ────────────────────────────────────────────────────

def test_repeated_push_of_unchanged_lesson_is_byte_identical(db_session, tmp_path):
    fw, lesson = _seed(db_session)
    base = os.path.join(str(tmp_path), TECH, DOM)

    res1 = content_sync.apply_push(db_session, f"{TECH}/{DOM}", [f"{PATH}/l1"], pool_dir=str(tmp_path))
    assert res1["ok"]
    first = _read_files(base)

    res2 = content_sync.apply_push(db_session, f"{TECH}/{DOM}", [f"{PATH}/l1"], pool_dir=str(tmp_path))
    assert res2["ok"]
    second = _read_files(base)

    for name in POOL_FILES:
        assert first[name] == second[name], f"{name} changed on a repeated push of unchanged content"


# ── 3.3: repeated pull leaves content unchanged ─────────────────────────────────────────────

def test_repeated_pull_of_unchanged_lesson_leaves_content_unchanged(db_session, tmp_path):
    fw, lesson = _seed(db_session)
    _write_pool(str(tmp_path), db_session, fw, lesson)
    # Remove from DB so the first pull actually creates it (pool_ahead -> pulled).
    db_session.delete(lesson)
    db_session.commit()

    res1 = content_sync.apply_pull(db_session, f"{TECH}/{DOM}", [f"{PATH}/l1"], pool_dir=str(tmp_path))
    assert res1["ok"]
    imported1 = db_session.query(ContentItem).filter(ContentItem.slug == "l1").first()
    sec1 = db_session.query(LessonSection).filter(LessonSection.lesson_id == imported1.id).first()
    assert sec1.content == "content l1"

    res2 = content_sync.apply_pull(db_session, f"{TECH}/{DOM}", [f"{PATH}/l1"], pool_dir=str(tmp_path))
    assert res2["ok"]
    db_session.expire_all()
    imported2 = db_session.query(ContentItem).filter(ContentItem.slug == "l1").first()
    sec2 = db_session.query(LessonSection).filter(LessonSection.lesson_id == imported2.id).first()
    assert sec2.content == "content l1"
    assert imported2.id == imported1.id, "the second pull must UPDATE the same row, not recreate it"

    d = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert d["artifacts"] == []


# ── 3.4: repeated pull DOES create a repeated LessonRevision snapshot (documented, not a bug) ──

def test_repeated_pull_creates_a_snapshot_each_time_by_design(db_session, tmp_path):
    """Per design D9: `import_content_pool` calls `snapshot_lesson` unconditionally for an
    existing lesson on every pull, even with no content change. This is EXISTING, ACCEPTED
    behavior made explicit here, not something this change suppresses or treats as a bug —
    a pull is "as undoable as a regenerate", and that undo history costs one row per pull."""
    fw, lesson = _seed(db_session)
    _write_pool(str(tmp_path), db_session, fw, lesson)

    content_sync.apply_pull(db_session, f"{TECH}/{DOM}", [f"{PATH}/l1"], pool_dir=str(tmp_path))
    count_after_first = db_session.query(LessonRevision).filter(
        LessonRevision.lesson_id == lesson.id).count()

    content_sync.apply_pull(db_session, f"{TECH}/{DOM}", [f"{PATH}/l1"], pool_dir=str(tmp_path))
    count_after_second = db_session.query(LessonRevision).filter(
        LessonRevision.lesson_id == lesson.id).count()

    assert count_after_second == count_after_first + 1, (
        "a repeated pull of unchanged content is expected to add one more snapshot row per call "
        "(design D9) — this is intentional undo-history behavior, not a defect"
    )
