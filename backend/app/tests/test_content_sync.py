# Praxis924 — CCSS Diff Engine regression suite (ADR 0016, Slice 1 gate).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Proves the five directional states and FREEZES the API response shape. The pool is written by
# serializing the seeded DB (via the shared canonical serializer), so `in_sync` holds by
# construction — then each test introduces exactly one divergence and asserts the classification.
#
# `unmanaged` (F1) is the fifth: DB content whose scope has no pool manifest at all. The tests below
# pin BOTH sides of that line — a pool-managed scope missing a lesson stays `db_ahead`, and a scope
# whose manifest exists but whose lessons.json is empty ALSO stays `db_ahead`. Only a missing
# manifest makes it `unmanaged`.

import json
import os

import pytest

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, GenerationStatus, LessonLevel, LessonSection, SectionType, Technology
from app.domains.curriculum.services import content_sync
from app.domains.curriculum.services.content_serialization import serialize_db_lesson

TECH, DOM, PATH = "t-sync", "d-sync", "p1"


def _add_lesson(db, fw, slug, order):
    item = ContentItem(
        framework_id=fw.id, title=slug.title(), slug=slug, topic="topic",
        level=LessonLevel.basic, order_index=order, content_format="text",
        raw_content=f"path: P1\nlesson: {slug}\ntopic: topic\nobjective: obj {slug}\nexclusions: a, b",
        status=ContentStatus.draft, generation_status=GenerationStatus.generated,
    )
    db.add(item)
    db.flush()
    db.add(LessonSection(lesson_id=item.id, section_type=SectionType.main_explanation,
                         order_index=0, content=f"content {slug}", score=8, rounds=0))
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
    """Write a v2 pool from the DB serialization — identical by construction, so a clean
    diff must report every lesson `in_sync`."""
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


def test_in_sync(db_session, tmp_path):
    fw = _seed(db_session)
    _write_pool(str(tmp_path), db_session, fw, ["l1", "l2"])
    d = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert d["summary"] == {"in_sync": 2, "pool_ahead": 0, "db_ahead": 0,
                            "unmanaged": 0, "diverged": 0}
    assert d["artifacts"] == []
    assert d["managed"] is True


def test_pool_ahead(db_session, tmp_path):
    fw = _seed(db_session)
    l3 = _add_lesson(db_session, fw, "l3", 2)   # in DB only long enough to serialize into the pool
    db_session.commit()
    _write_pool(str(tmp_path), db_session, fw, ["l1", "l2", "l3"])
    db_session.delete(l3)                        # now the pool has l3, the DB does not
    db_session.commit()
    d = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert d["summary"]["pool_ahead"] == 1 and d["summary"]["in_sync"] == 2
    assert any(a["state"] == "pool_ahead" and a["slug"] == "l3" for a in d["artifacts"])


def test_db_ahead(db_session, tmp_path):
    fw = _seed(db_session)
    _write_pool(str(tmp_path), db_session, fw, ["l1", "l2"])
    _add_lesson(db_session, fw, "l4", 3)         # in the DB, never in the pool
    db_session.commit()
    d = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert d["summary"]["db_ahead"] == 1 and d["summary"]["in_sync"] == 2
    assert any(a["state"] == "db_ahead" and a["slug"] == "l4" for a in d["artifacts"])


def test_diverged(db_session, tmp_path):
    fw = _seed(db_session)
    _write_pool(str(tmp_path), db_session, fw, ["l1", "l2"])
    l1 = db_session.query(ContentItem).filter(
        ContentItem.slug == "l1", ContentItem.framework_id == fw.id).first()
    sec = db_session.query(LessonSection).filter(LessonSection.lesson_id == l1.id).first()
    sec.content = "EDITED IN DB"                 # same lesson, different content
    db_session.commit()
    d = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert d["summary"]["diverged"] == 1 and d["summary"]["in_sync"] == 1
    assert any(a["state"] == "diverged" and a["slug"] == "l1" for a in d["artifacts"])


def test_response_schema_is_frozen(db_session, tmp_path):
    """Freezes the API contract (ADR 0016). If these shapes change, this test fails on purpose.
    Every artifact carries the backend-decided `selectable` + `recommended_action` so the frontend
    never re-derives them (Developer Contract invariant 2)."""
    fw = _seed(db_session)
    _write_pool(str(tmp_path), db_session, fw, ["l1", "l2"])
    _add_lesson(db_session, fw, "l9", 9)            # one db_ahead artifact to inspect
    db_session.commit()

    diff = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert set(diff) == {"scope", "managed", "summary", "pool_revision", "db_revision", "artifacts"}
    assert set(diff["summary"]) == {"in_sync", "pool_ahead", "db_ahead", "unmanaged", "diverged"}
    assert diff["scope"] == f"{TECH}/{DOM}"
    assert diff["artifacts"], "expected an artifact for the db_ahead lesson"
    art = diff["artifacts"][0]
    assert set(art) == {"kind", "path", "slug", "state", "selectable", "recommended_action"}
    assert art["state"] == "db_ahead"
    assert art["recommended_action"] == "sync_to_pool" and art["selectable"] is True

    status = content_sync.status(db_session, pool_dir=str(tmp_path))
    assert set(status) == {"synced", "counts", "last_sync_at", "scopes"}
    assert set(status["counts"]) == {"in_sync", "pool_ahead", "db_ahead", "unmanaged", "diverged"}
    assert isinstance(status["synced"], bool)
    assert status["scopes"] and set(status["scopes"][0]) == {"scope", "managed", "summary"}


def test_diverged_is_not_bulk_selectable(db_session, tmp_path):
    """Diverged needs a human direction (invariant): not selectable, action = manual_review."""
    fw = _seed(db_session)
    _write_pool(str(tmp_path), db_session, fw, ["l1", "l2"])
    l1 = db_session.query(ContentItem).filter(
        ContentItem.slug == "l1", ContentItem.framework_id == fw.id).first()
    sec = db_session.query(LessonSection).filter(LessonSection.lesson_id == l1.id).first()
    sec.content = "EDITED"
    db_session.commit()
    d = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    art = next(a for a in d["artifacts"] if a["state"] == "diverged")
    assert art["selectable"] is False and art["recommended_action"] == "manual_review"


# ---- F1: reporting covers DB-only content (pool ∪ DB) ----

def test_db_only_scope_is_enumerated_and_unmanaged(db_session, tmp_path):
    """The F1 regression: a scope the pool has never heard of must be REPORTED, not omitted.
    Before this, `status()` looped the pool alone, so these lessons were in no state at all."""
    _seed(db_session)                                  # DB has t-sync/d-sync; the pool is empty
    st = content_sync.status(db_session, pool_dir=str(tmp_path))
    assert [s["scope"] for s in st["scopes"]] == [f"{TECH}/{DOM}"]
    assert st["counts"]["unmanaged"] == 2
    assert st["counts"]["db_ahead"] == 0, "a scope with no manifest is unmanaged, never db_ahead"
    assert st["scopes"][0]["managed"] is False


def test_db_ahead_survives_alongside_unmanaged(db_session, tmp_path):
    """The two states must not collapse: a pool-MANAGED scope missing one lesson stays `db_ahead`."""
    fw = _seed(db_session)
    _write_pool(str(tmp_path), db_session, fw, ["l1", "l2"])
    _add_lesson(db_session, fw, "l4", 3)
    db_session.commit()
    d = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert d["managed"] is True
    assert d["summary"]["db_ahead"] == 1 and d["summary"]["unmanaged"] == 0


def test_manifest_present_but_no_lessons_is_db_ahead_not_unmanaged(db_session, tmp_path):
    """Pins the D2 rule. An empty/broken pool scope means 'the pool knows this domain and its
    content is missing' — `db_ahead`. Keying on 'the pool hash dict is empty' instead of on
    manifest presence would mislabel it as never-canonicalised."""
    fw = _seed(db_session)
    _write_pool(str(tmp_path), db_session, fw, ["l1", "l2"])
    base = os.path.join(str(tmp_path), TECH, DOM)
    with open(os.path.join(base, "lessons.json"), "w", encoding="utf-8") as f:
        json.dump({}, f)                               # manifest stays; the lesson list is emptied
    d = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert d["managed"] is True
    assert d["summary"]["db_ahead"] == 2 and d["summary"]["unmanaged"] == 0


def test_unmanaged_is_not_bulk_selectable(db_session, tmp_path):
    """Reported with an honest action, but never swept into a bulk push: first canonicalisation of a
    whole domain is a deliberate act. (The apply API still accepts an explicit push.)"""
    _seed(db_session)
    d = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    arts = [a for a in d["artifacts"] if a["state"] == "unmanaged"]
    assert len(arts) == 2
    assert all(a["selectable"] is False for a in arts)
    assert all(a["recommended_action"] == "sync_to_pool" for a in arts)


def test_unmanaged_content_forces_synced_false(db_session, tmp_path):
    """A badge reading 'synced' while lessons sit outside the pool would be false."""
    fw = _seed(db_session)
    _write_pool(str(tmp_path), db_session, fw, ["l1", "l2"])
    st = content_sync.status(db_session, pool_dir=str(tmp_path))
    assert st["synced"] is True and st["counts"]["unmanaged"] == 0

    # A second technology/domain that the pool has never heard of.
    other = Technology(name="Other", slug="t-other")
    db_session.add(other)
    db_session.flush()
    odom = Domain(technology_id=other.id, name="OD", slug="d-other", kind="core")
    db_session.add(odom)
    db_session.flush()
    ofw = Framework(domain_id=odom.id, name="OP", slug="p-other", order_index=0)
    db_session.add(ofw)
    db_session.flush()
    _add_lesson(db_session, ofw, "o1", 0)
    db_session.commit()

    st2 = content_sync.status(db_session, pool_dir=str(tmp_path))
    assert st2["counts"]["unmanaged"] == 1
    assert st2["synced"] is False, "unmanaged content must block a synced verdict"
    assert {s["scope"] for s in st2["scopes"]} == {f"{TECH}/{DOM}", "t-other/d-other"}


def test_list_pool_scopes_stays_pool_only(db_session, tmp_path):
    """Protects the CI content gate's contract: it asserts a fresh pool-built DB is 100% in_sync, so
    its enumeration must keep meaning 'the scopes the pool ships' even when the DB holds more."""
    fw = _seed(db_session)
    _write_pool(str(tmp_path), db_session, fw, ["l1", "l2"])
    extra = Technology(name="Extra", slug="t-extra")
    db_session.add(extra)
    db_session.flush()
    edom = Domain(technology_id=extra.id, name="ED", slug="d-extra", kind="core")
    db_session.add(edom)
    db_session.flush()
    efw = Framework(domain_id=edom.id, name="EP", slug="p-extra", order_index=0)
    db_session.add(efw)
    db_session.flush()
    _add_lesson(db_session, efw, "e1", 0)
    db_session.commit()

    assert content_sync.list_pool_scopes(str(tmp_path)) == [(TECH, DOM)]
    assert ("t-extra", "d-extra") in content_sync.list_db_scopes(db_session)
    # Sorted, so `t-extra` precedes `t-sync` — the union is order-stable, which is what makes the
    # scope list in the API response deterministic.
    assert content_sync.list_all_scopes(db_session, str(tmp_path)) == [
        ("t-extra", "d-extra"), (TECH, DOM)]


# ---- Slice 3A: Apply (selected only) + mandatory Verify + authoring guard ----

def test_apply_pull_selected_and_verified(db_session, tmp_path):
    fw = _seed(db_session)                                   # DB: l1, l2
    _add_lesson(db_session, fw, "l3", 2)
    _add_lesson(db_session, fw, "l4", 3)
    db_session.commit()
    _write_pool(str(tmp_path), db_session, fw, ["l1", "l2", "l3", "l4"])
    for s in ("l3", "l4"):                                   # remove from DB -> both pool_ahead
        db_session.delete(db_session.query(ContentItem).filter(
            ContentItem.slug == s, ContentItem.framework_id == fw.id).first())
    db_session.commit()

    res = content_sync.apply_pull(db_session, f"{TECH}/{DOM}", [f"{PATH}/l3"], pool_dir=str(tmp_path))
    assert res["ok"] and res["verification"]["verified"] and res["verification"]["artifacts_verified"] == 1
    assert db_session.query(ContentItem).filter(       # l3 pulled into the DB
        ContentItem.slug == "l3", ContentItem.framework_id == fw.id).first() is not None
    d = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert not any(a["slug"] == "l3" for a in d["artifacts"])                  # l3 now in_sync
    assert any(a["slug"] == "l4" and a["state"] == "pool_ahead" for a in d["artifacts"])  # l4 untouched


def test_apply_push_selected_merges_only_selection(db_session, tmp_path):
    fw = _seed(db_session)
    _write_pool(str(tmp_path), db_session, fw, ["l1", "l2"])  # pool in sync with l1, l2
    _add_lesson(db_session, fw, "l5", 5)                      # DB-only -> db_ahead
    _add_lesson(db_session, fw, "l6", 6)                      # DB-only -> db_ahead
    db_session.commit()

    res = content_sync.apply_push(db_session, f"{TECH}/{DOM}", [f"{PATH}/l5"], pool_dir=str(tmp_path))
    assert res["ok"] and res["verification"]["verified"]
    assert "lessons.json" in res["files_changed"]
    d = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert not any(a["slug"] == "l5" for a in d["artifacts"])                  # l5 pushed -> in_sync
    assert any(a["slug"] == "l6" and a["state"] == "db_ahead" for a in d["artifacts"])   # l6 untouched


def test_apply_push_upgrades_a_v1_scope_instead_of_corrupting_it(db_session, tmp_path):
    """A v1 scope keys sections/exercises flat by lesson slug. Pushing into it used to crash
    (and would have mixed v1 and v2 keys); it must come out a whole, readable v2 scope."""
    fw = _seed(db_session)
    _write_pool(str(tmp_path), db_session, fw, ["l1", "l2"])
    base = os.path.join(str(tmp_path), TECH, DOM)

    def rewrite(name, fn):
        path = os.path.join(base, name)
        data = json.load(open(path, encoding="utf-8"))
        json.dump(fn(data), open(path, "w", encoding="utf-8"))

    rewrite("manifest.json", lambda m: {**m, "schema_version": 1})
    rewrite("sections.json", lambda d: d[PATH])     # flatten to v1: lesson slug -> sections
    rewrite("exercises.json", lambda d: d[PATH])
    assert content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))["artifacts"] == []

    _add_lesson(db_session, fw, "l5", 5)
    db_session.commit()
    res = content_sync.apply_push(db_session, f"{TECH}/{DOM}", [f"{PATH}/l5"], pool_dir=str(tmp_path))

    assert res["ok"] and res["verification"]["verified"]
    manifest = json.load(open(os.path.join(base, "manifest.json"), encoding="utf-8"))
    sections = json.load(open(os.path.join(base, "sections.json"), encoding="utf-8"))
    assert manifest["schema_version"] == 2
    assert set(sections) == {PATH} and set(sections[PATH]) == {"l1", "l2", "l5"}
    assert manifest["counts"]["lessons"] == 3
    # The untouched lessons survived the upgrade unchanged: nothing else diverges.
    assert content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))["artifacts"] == []


def test_verify_fails_when_apply_cannot_converge(db_session, tmp_path):
    """A pull of a lesson that isn't in the pool can't sync it — Verify must FAIL (ok=False),
    which is what drives the endpoint's 409 (Contract §8: never a bare 200)."""
    fw = _seed(db_session)
    _write_pool(str(tmp_path), db_session, fw, ["l1", "l2"])   # pool has only l1, l2
    _add_lesson(db_session, fw, "l5", 5)                        # db_ahead, absent from the pool
    db_session.commit()
    res = content_sync.apply_pull(db_session, f"{TECH}/{DOM}", [f"{PATH}/l5"], pool_dir=str(tmp_path))
    assert res["ok"] is False and res["verification"]["verified"] is False
    assert res["verification"]["remaining_changes"] == 1
    assert f"{PATH}/l5" in res["verification"]["remaining"]


def test_pull_preserves_existing_publication_status(db_session, tmp_path):
    """CCSS §5: sync moves content, never publication state. Re-pulling a PUBLISHED lesson (even
    with status='draft') must keep it published — sync can never silently unpublish."""
    fw = _seed(db_session)
    l1 = db_session.query(ContentItem).filter(
        ContentItem.slug == "l1", ContentItem.framework_id == fw.id).first()
    l1.status = ContentStatus.published
    db_session.commit()
    _write_pool(str(tmp_path), db_session, fw, ["l1", "l2"])

    content_sync.apply_pull(db_session, f"{TECH}/{DOM}", [f"{PATH}/l1"], status="draft", pool_dir=str(tmp_path))
    l1b = db_session.query(ContentItem).filter(
        ContentItem.slug == "l1", ContentItem.framework_id == fw.id).first()
    assert l1b.status == ContentStatus.published   # still published, NOT reset to draft


def test_authoring_env_defaults_false():
    from app.core.config import settings
    assert settings.CONTENT_AUTHORING_ENV is False   # governance-safe default (Contract §9)


def test_push_forbidden_in_production(db_session, monkeypatch):
    from fastapi import HTTPException
    from app.domains.curriculum.api import admin
    from app.core.config import settings
    monkeypatch.setattr(settings, "CONTENT_AUTHORING_ENV", False, raising=False)
    with pytest.raises(HTTPException) as ei:
        admin.sync_push({"scope": f"{TECH}/{DOM}"}, db=db_session, admin=None)
    assert ei.value.status_code == 403


# ---- Slice 3B: capabilities + Sync History (observational) ----

def test_capabilities_reflect_environment(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "CONTENT_AUTHORING_ENV", False, raising=False)
    assert content_sync.capabilities() == {"can_pull": True, "can_push": False, "environment": "production"}
    monkeypatch.setattr(settings, "CONTENT_AUTHORING_ENV", True, raising=False)
    cap = content_sync.capabilities()
    assert cap["can_push"] is True and cap["environment"] == "authoring"


def test_sync_run_recorded_and_listed(db_session, tmp_path):
    from app.domains.curriculum.models.content import SyncRun
    fw = _seed(db_session)
    _add_lesson(db_session, fw, "l3", 2)
    db_session.commit()
    _write_pool(str(tmp_path), db_session, fw, ["l1", "l2", "l3"])
    db_session.delete(db_session.query(ContentItem).filter(
        ContentItem.slug == "l3", ContentItem.framework_id == fw.id).first())
    db_session.commit()

    res = content_sync.apply_pull(db_session, f"{TECH}/{DOM}", [f"{PATH}/l3"], pool_dir=str(tmp_path))
    content_sync.record_sync_run(db_session, actor_id=None, result=res, selected=[f"{PATH}/l3"],
                                 started_at=content_sync.utcnow(), finished_at=content_sync.utcnow())
    runs = content_sync.list_sync_runs(db_session)
    assert db_session.query(SyncRun).count() == 1
    assert runs[0]["direction"] == "pull" and runs[0]["result"] == "success"
    assert runs[0]["scope"] == f"{TECH}/{DOM}" and runs[0]["verified"] == 1
    assert runs[0]["from_revision"] and runs[0]["to_revision"]
