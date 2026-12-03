# Praxis924 — publish -> pool auto-sync regression suite.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Publishing a lesson (either `publish_content`'s first-ever publish, or
# `publish_lesson_draft`'s draft-to-live) must automatically leave the canonical
# content_pool in_sync for EXACTLY that lesson — see admin.py's
# `_auto_sync_published_lesson` and content_sync.py's `scope_and_key_for_lesson`.
#
# Covers the six scenarios from the approved diagnosis:
#   (a) draft generation never touches the pool
#   (b) publish auto-updates the pool
#   (c) DB and pool converge to in_sync
#   (d) unrelated lessons/frameworks are byte-identical, untouched
#   (e) a failed auto-sync leaves the lesson published and retryable (never rolled back)
#   (f) the existing manual Review & Sync (apply_push) still works afterwards

import json
import os
import uuid

import pytest

from app.domains.curriculum.api.admin import _auto_sync_published_lesson
from app.core.config import settings
from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, GenerationStatus, LessonLevel, LessonSection, SectionType, Technology
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.curriculum.services import content_sync
from app.domains.curriculum.services.content_serialization import serialize_db_lesson
from app.domains.curriculum.services.lesson_revisions import get_open_draft, publish_draft, save_draft

TECH, DOM, PATH = "t-autosync", "d-autosync", "p-autosync"


def _admin_user(db):
    u = User(
        email=f"autosync-admin-{uuid.uuid4().hex[:8]}@praxis-dev.com",
        password_hash=get_password_hash("strongPassword123!"),
        full_name="Autosync Admin", experience_level=ExperienceLevel.fresher,
        target_role="Python Developer", role=UserRole.admin, is_active=True,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _lesson(db, fw, slug, order, *, published=True):
    item = ContentItem(
        framework_id=fw.id, title=slug.title(), slug=slug, topic="topic",
        level=LessonLevel.basic, order_index=order, content_format="text",
        raw_content=f"path: P1\nlesson: {slug}\ntopic: topic\nobjective: obj {slug}\nexclusions:",
        status=ContentStatus.published if published else ContentStatus.draft,
        generation_status=GenerationStatus.generated,
    )
    db.add(item)
    db.flush()
    db.add(LessonSection(lesson_id=item.id, section_type=SectionType.main_explanation,
                         order_index=0, content=f"original content {slug}", score=8, rounds=0))
    db.add(Exercise(lesson_id=item.id, slot_key="mcq.std.01", exercise_type=ExerciseType.mcq,
                    order_index=0, question=f"q {slug}", options=json.dumps(["a", "b"]),
                    answer="a", solution="because"))
    db.flush()
    return item


def _seed(db, *, tech=TECH, dom=DOM, path=PATH, lessons=("l1", "l2")):
    t = Technology(name="T", slug=tech)
    db.add(t)
    db.flush()
    d = Domain(technology_id=t.id, name="D", slug=dom, kind="core")
    db.add(d)
    db.flush()
    fw = Framework(domain_id=d.id, name="P1", slug=path, order_index=0)
    db.add(fw)
    db.flush()
    items = {ls: _lesson(db, fw, ls, i) for i, ls in enumerate(lessons)}
    db.commit()
    return fw, items


def _write_pool_matching_db(tmp, db, fw, tech=TECH, dom=DOM):
    """Write a v2 pool that serializes the CURRENT DB state — in_sync by construction."""
    base = os.path.join(tmp, tech, dom)
    os.makedirs(base, exist_ok=True)
    lessons_by_path, sections, exercises = {fw.slug: []}, {fw.slug: {}}, {fw.slug: {}}
    for lesson in db.query(ContentItem).filter(ContentItem.framework_id == fw.id).all():
        ld, secs, exs = serialize_db_lesson(db, lesson)
        lessons_by_path[fw.slug].append(ld)
        sections[fw.slug][lesson.slug] = secs
        exercises[fw.slug][lesson.slug] = exs

    def dump(name, data):
        with open(os.path.join(base, name), "w", encoding="utf-8") as f:
            json.dump(data, f)

    dump("manifest.json", {"schema_version": 2,
                           "technology": {"slug": tech, "name": "T"},
                           "domain": {"slug": dom, "name": "D", "kind": "core"}, "counts": {}})
    dump("learning-paths.json", {"paths": [{"slug": fw.slug, "name": fw.name,
         "learning_level": getattr(fw.learning_level, "value", fw.learning_level)}]})
    dump("lessons.json", lessons_by_path)
    dump("sections.json", sections)
    dump("exercises.json", exercises)


def _read(tmp, tech, dom, name):
    with open(os.path.join(tmp, tech, dom, name), encoding="utf-8") as f:
        return f.read()


@pytest.fixture(autouse=True)
def _authoring_env(monkeypatch):
    """Every test in this file exercises the authoring path unless it explicitly turns
    this off — production-safety is covered by its own dedicated test below."""
    monkeypatch.setattr(settings, "CONTENT_AUTHORING_ENV", True, raising=False)


# ── (a) draft generation never touches the pool ─────────────────────────────────────
def test_save_draft_never_touches_the_pool(db_session, tmp_path, monkeypatch):
    monkeypatch.setattr(content_sync, "default_pool_dir", lambda: str(tmp_path))
    fw, items = _seed(db_session)
    _write_pool_matching_db(str(tmp_path), db_session, fw)
    before = _read(str(tmp_path), TECH, DOM, "sections.json")

    save_draft(db_session, items["l1"].id,
               sections=[{"section_type": "main_explanation", "content": "AI-proposed new content",
                         "score": 9, "rounds": 0, "order_index": 0}])

    after = _read(str(tmp_path), TECH, DOM, "sections.json")
    assert before == after, "a draft must never write to the pool"
    d = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert d["summary"]["diverged"] == 0 and d["summary"]["db_ahead"] == 0, (
        "the live lesson is unchanged by a draft, so the pool diff must still read in_sync"
    )


# ── (b) + (c): publish auto-updates the pool and converges to in_sync ───────────────
def test_publish_draft_triggers_auto_sync_and_converges(db_session, tmp_path, monkeypatch):
    monkeypatch.setattr(content_sync, "default_pool_dir", lambda: str(tmp_path))
    fw, items = _seed(db_session)
    _write_pool_matching_db(str(tmp_path), db_session, fw)  # baseline: fully in_sync
    admin = _admin_user(db_session)
    lesson_a = items["l1"]

    save_draft(db_session, lesson_a.id,
               sections=[{"section_type": "main_explanation", "content": "brand new published prose",
                         "score": 9, "rounds": 0, "order_index": 0}],
               exercises=[{"slot_key": "mcq.std.01", "exercise_type": "mcq",
                          "question": "new q", "options": json.dumps(["x", "y"]),
                          "answer": "x", "solution": "because", "objective": "", "order_index": 0}])
    draft = get_open_draft(db_session, lesson_a.id)
    publish_draft(db_session, lesson_a.id, draft.id, actor_id=admin.id)

    # Before the hook: pool still holds the OLD prose, so the scope has diverged.
    pre = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert pre["summary"]["diverged"] == 1 or pre["summary"]["db_ahead"] == 1

    _auto_sync_published_lesson(db_session, lesson_a.id, admin)

    post = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert post["artifacts"] == [], f"expected fully in_sync after auto-sync, got {post}"
    assert "brand new published prose" in _read(str(tmp_path), TECH, DOM, "sections.json")


# ── (d) unrelated lessons/frameworks are byte-identical, untouched ──────────────────
def test_autosync_does_not_touch_an_unrelated_lesson(db_session, tmp_path, monkeypatch):
    monkeypatch.setattr(content_sync, "default_pool_dir", lambda: str(tmp_path))
    fw, items = _seed(db_session, lessons=("l1", "l2"))
    _write_pool_matching_db(str(tmp_path), db_session, fw)
    admin = _admin_user(db_session)
    lesson_a, lesson_b = items["l1"], items["l2"]

    # Compared as parsed JSON, not raw bytes: `_merge_into_pool` (real production code,
    # untouched by this change) always re-serializes the WHOLE file with `indent=2` on any
    # write, so an untouched lesson's formatting can shift even though its DATA does not —
    # "byte-identical" is about content, and content is exactly what these assert.
    exercises_before = json.loads(_read(str(tmp_path), TECH, DOM, "exercises.json"))
    lessons_before = json.loads(_read(str(tmp_path), TECH, DOM, "lessons.json"))
    l2_before = next(x for x in lessons_before[fw.slug] if x["slug"] == "l2")

    save_draft(db_session, lesson_a.id,
               sections=[{"section_type": "main_explanation", "content": "only l1 changes",
                         "score": 9, "rounds": 0, "order_index": 0}])
    draft = get_open_draft(db_session, lesson_a.id)
    publish_draft(db_session, lesson_a.id, draft.id, actor_id=admin.id)
    _auto_sync_published_lesson(db_session, lesson_a.id, admin)

    exercises_after = json.loads(_read(str(tmp_path), TECH, DOM, "exercises.json"))
    lessons_after = json.loads(_read(str(tmp_path), TECH, DOM, "lessons.json"))
    l2_after = next(x for x in lessons_after[fw.slug] if x["slug"] == "l2")

    assert exercises_before[fw.slug]["l2"] == exercises_after[fw.slug]["l2"], (
        "l2's exercises must be untouched"
    )
    assert l2_before == l2_after, "l2's lesson metadata must be untouched"
    d = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert not any(a["slug"] == "l2" for a in d["artifacts"]), "l2 must stay in_sync throughout"


# ── (e) a failed auto-sync leaves the lesson published and retryable ────────────────
def test_failed_autosync_does_not_undo_the_publish_and_stays_retryable(
    db_session, tmp_path, monkeypatch,
):
    monkeypatch.setattr(content_sync, "default_pool_dir", lambda: str(tmp_path))
    fw, items = _seed(db_session)
    _write_pool_matching_db(str(tmp_path), db_session, fw)
    admin = _admin_user(db_session)
    lesson_a = items["l1"]

    save_draft(db_session, lesson_a.id,
               sections=[{"section_type": "main_explanation", "content": "published despite sync failure",
                         "score": 9, "rounds": 0, "order_index": 0}])
    draft = get_open_draft(db_session, lesson_a.id)
    publish_draft(db_session, lesson_a.id, draft.id, actor_id=admin.id)

    def _boom(*_a, **_k):
        raise RuntimeError("simulated pool-write failure")
    monkeypatch.setattr(content_sync, "apply_push", _boom)

    _auto_sync_published_lesson(db_session, lesson_a.id, admin)  # must not raise

    # The publish itself is untouched — it committed before the hook ever ran.
    live = db_session.query(ContentItem).filter(ContentItem.id == lesson_a.id).first()
    assert live.status == ContentStatus.published
    assert live.sections[0].content == "published despite sync failure"

    # The db session must still be usable for whatever the route does next.
    assert db_session.query(ContentItem).filter(ContentItem.id == lesson_a.id).first() is not None

    # And the lesson is left in a genuinely retryable pending state — the SAME signal
    # the existing Sync Status page already surfaces for any other pending lesson.
    d = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert any(a["slug"] == "l1" for a in d["artifacts"]), (
        "a failed auto-sync must leave the lesson diverged/db_ahead, not silently in_sync"
    )
    return fw, items, admin  # reused by the next test's manual-retry scenario


# ── (f) the existing manual Review & Sync still works after an auto-sync failure ────
def test_manual_push_still_recovers_after_a_failed_autosync(db_session, tmp_path, monkeypatch):
    monkeypatch.setattr(content_sync, "default_pool_dir", lambda: str(tmp_path))
    fw, items = _seed(db_session)
    _write_pool_matching_db(str(tmp_path), db_session, fw)
    admin = _admin_user(db_session)
    lesson_a = items["l1"]

    save_draft(db_session, lesson_a.id,
               sections=[{"section_type": "main_explanation", "content": "recovered via manual sync",
                         "score": 9, "rounds": 0, "order_index": 0}])
    draft = get_open_draft(db_session, lesson_a.id)
    publish_draft(db_session, lesson_a.id, draft.id, actor_id=admin.id)

    monkeypatch.setattr(content_sync, "apply_push", lambda *_a, **_k: (_ for _ in ()).throw(
        RuntimeError("simulated pool-write failure")))
    _auto_sync_published_lesson(db_session, lesson_a.id, admin)  # induces the failure
    monkeypatch.undo()  # restore the real apply_push — this is the manual Review & Sync path

    result = content_sync.apply_push(
        db_session, f"{TECH}/{DOM}", [f"{PATH}/l1"], pool_dir=str(tmp_path),
    )
    assert result["ok"] and result["verification"]["verified"]
    d = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert d["artifacts"] == []


# ── scope_and_key_for_lesson: resolution + safe failure ─────────────────────────────
def test_scope_and_key_for_lesson_resolves(db_session):
    fw, items = _seed(db_session)
    resolved = content_sync.scope_and_key_for_lesson(db_session, items["l1"].id)
    assert resolved == (f"{TECH}/{DOM}", f"{PATH}/l1")


def test_scope_and_key_for_lesson_none_for_unknown_lesson(db_session):
    assert content_sync.scope_and_key_for_lesson(db_session, uuid.uuid4()) is None


def test_scope_and_key_for_lesson_none_for_soft_deleted_framework(db_session):
    from datetime import datetime, timezone
    fw, items = _seed(db_session)
    fw.deleted_at = datetime.now(timezone.utc)
    db_session.commit()
    assert content_sync.scope_and_key_for_lesson(db_session, items["l1"].id) is None


# ── production safety: the hook must not touch the filesystem outside authoring ─────
def test_autosync_is_a_noop_outside_authoring_env(db_session, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "CONTENT_AUTHORING_ENV", False, raising=False)
    monkeypatch.setattr(content_sync, "default_pool_dir", lambda: str(tmp_path))
    fw, items = _seed(db_session)
    _write_pool_matching_db(str(tmp_path), db_session, fw)
    admin = _admin_user(db_session)
    before = _read(str(tmp_path), TECH, DOM, "sections.json")

    save_draft(db_session, items["l1"].id,
               sections=[{"section_type": "main_explanation", "content": "should not sync",
                         "score": 9, "rounds": 0, "order_index": 0}])
    draft = get_open_draft(db_session, items["l1"].id)
    publish_draft(db_session, items["l1"].id, draft.id, actor_id=admin.id)
    _auto_sync_published_lesson(db_session, items["l1"].id, admin)  # must no-op

    after = _read(str(tmp_path), TECH, DOM, "sections.json")
    assert before == after, "outside an authoring env the hook must never write the pool"


# ── route-level wiring: the two real endpoints actually call the hook ───────────────
def _headers(client, user):
    r = client.post("/api/v1/auth/token",
                    json={"email": user.email, "password": "strongPassword123!"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_publish_content_route_triggers_autosync(client, db_session, tmp_path, monkeypatch):
    """First-ever publish: the pool starts with NO manifest for this scope at all (this
    lesson has never been canonicalised), matching a genuinely new lesson's real history."""
    monkeypatch.setattr(content_sync, "default_pool_dir", lambda: str(tmp_path))
    fw, items = _seed(db_session, lessons=("l1",), path=f"{PATH}-first")
    admin = _admin_user(db_session)
    headers = _headers(client, admin)

    # Simulate an un-published, freshly generated lesson (first-ever publish path) —
    # never written to the pool before, so the scope starts entirely unmanaged.
    lesson = items["l1"]
    lesson.status = ContentStatus.draft
    db_session.commit()
    pre = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert pre["managed"] is False, "the pool must not know this scope yet"

    resp = client.post(f"/api/v1/admin/content/{lesson.id}/publish", headers=headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "published"

    d = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert d["managed"] is True and d["artifacts"] == [], (
        f"expected the scope canonicalised and in_sync after the real publish route, got {d}"
    )


def test_publish_draft_route_triggers_autosync(client, db_session, tmp_path, monkeypatch):
    monkeypatch.setattr(content_sync, "default_pool_dir", lambda: str(tmp_path))
    fw, items = _seed(db_session, lessons=("l1",))
    _write_pool_matching_db(str(tmp_path), db_session, fw)
    admin = _admin_user(db_session)
    headers = _headers(client, admin)
    lesson = items["l1"]

    save_draft(db_session, lesson.id,
               sections=[{"section_type": "main_explanation", "content": "via the real HTTP route",
                         "score": 9, "rounds": 0, "order_index": 0}])
    draft = get_open_draft(db_session, lesson.id)

    resp = client.post(
        f"/api/v1/admin/content/{lesson.id}/revisions/{draft.id}/publish-draft", headers=headers,
    )
    assert resp.status_code == 200, resp.text

    d = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert d["artifacts"] == [], f"expected in_sync after the real publish-draft route, got {d}"
    assert "via the real HTTP route" in _read(str(tmp_path), TECH, DOM, "sections.json")
