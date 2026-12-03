# Praxis924 — P0 5.1/5.2/5.3: `generate-batch` isolation and partial-failure contract.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# `generate_content_batch` (admin.py) claims three things in its own docstring that had no
# behavioral test before this file (only a structural source-text check in
# test_research_generate_refusal.py::test_both_generate_doors_resolve_research_before_enqueueing,
# which proves the refusal exists on both doors but says nothing about isolation or batch
# behavior at all):
#
#   1. "One durable run per lesson — NOT one run covering many lessons."
#   2. "No external provider calls happen here... a 20-lesson batch costs the same external
#      quota as a 1-lesson batch: zero."
#   3. "A lesson that cannot be enqueued... is reported in `skipped` and does NOT abort the
#      batch."
#
# These tests exercise the real route (`client`, real auth) and assert on OBSERVABLE BEHAVIOR
# (call counts, response bodies, DB state) — never on source text — so a future regression in
# any of the three claims above fails a test, not just a docstring.

import uuid

import pytest

from app.domains.curriculum.models.content import ContentItem, ContentStatus, DataSource, DataSourceStatus, Domain, Framework, GenerationStatus, LessonLevel, Technology
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.core.security import get_password_hash
from app.domains.curriculum.services.research_control import set_platform_setting


def _admin(db):
    u = User(
        email=f"batch-admin-{uuid.uuid4().hex[:8]}@praxis-dev.com",
        password_hash=get_password_hash("strongPassword123!"),
        full_name="Batch Admin", experience_level=ExperienceLevel.fresher,
        target_role="Python Developer", role=UserRole.admin, is_active=True,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _headers(client, user) -> dict:
    r = client.post("/api/v1/auth/token",
                    json={"email": user.email, "password": "strongPassword123!"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _framework(db, *, pack: str | None = None):
    """A framework, optionally with a research pack (mirrors G8's fixture shape)."""
    sfx = uuid.uuid4().hex[:8]
    tech = Technology(name="BatchT", slug=f"batch-tech-{sfx}")
    db.add(tech)
    db.flush()
    dom = Domain(technology_id=tech.id, name="BatchD", slug=f"batch-dom-{sfx}", kind="core")
    db.add(dom)
    db.flush()
    fw = Framework(domain_id=dom.id, name="BatchP", slug=f"batch-path-{sfx}", order_index=0)
    db.add(fw)
    db.flush()
    if pack is not None:
        db.add(DataSource(
            framework_id=fw.id, name="research:Batch@1.0", kind="research",
            status=DataSourceStatus.ready if pack == "ready" else DataSourceStatus.indexing,
            is_disabled=False, embedded=True, chunk_count=5,
            pinned_version="1.0", license="MIT", trust_tier=100,
        ))
    db.commit()
    return fw


def _lesson(db, fw, *, raw_content="objective: prove batch isolation",
            status=GenerationStatus.pending):
    sfx = uuid.uuid4().hex[:8]
    item = ContentItem(
        framework_id=fw.id, title=f"Batch lesson {sfx}", slug=f"batch-lesson-{sfx}", topic="t",
        level=LessonLevel.basic, order_index=0, content_format="text",
        raw_content=raw_content, status=ContentStatus.draft, generation_status=status,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def _batch(client, headers, lesson_ids, **extra):
    payload = {"lesson_ids": [str(i) for i in lesson_ids], **extra}
    return client.post("/api/v1/admin/content/generate-batch", json=payload, headers=headers)


@pytest.fixture(autouse=True)
def _platform_research_on(db_session):
    set_platform_setting(db_session, True)
    db_session.commit()


# ── 5.1: one durable run per lesson, not one run for many ──────────────────────────────────

def test_one_enqueue_call_per_lesson_not_one_call_for_the_batch(client, db_session, monkeypatch):
    """If the batch ever collapsed to a single shared run, this would observe either one call
    total (wrong) or calls sharing one `item` across lessons (wrong) instead of N distinct
    per-lesson calls — which is what "each lesson does its own retrieval" depends on."""
    calls = []
    monkeypatch.setattr(
        "app.domains.curriculum.workflows.generation_workflow.enqueue_lesson_generation",
        lambda db, item, **kw: calls.append(item.id),
    )
    fw = _framework(db_session)
    lessons = [_lesson(db_session, fw) for _ in range(3)]

    r = _batch(client, _headers(client, _admin(db_session)), [l.id for l in lessons])
    assert r.status_code == 202, r.text
    body = r.json()
    assert sorted(str(i) for i in body["queued"]) == sorted(str(l.id) for l in lessons)

    # The real assertion: exactly one call per lesson, each with a DISTINCT item — never one
    # call handling multiple ids, never lessons sharing a call.
    assert len(calls) == 3
    assert set(calls) == {l.id for l in lessons}


# ── 5.2: zero external provider-registry construction, regardless of batch size ────────────

def test_batch_never_constructs_a_research_provider_regardless_of_batch_size(
    client, db_session, monkeypatch,
):
    """Tavily/Jina/GitHub-license clients are constructed lazily by
    `ResearchProviderRegistry._resolve` (the single choke point all three provider properties
    go through). Patching it to raise turns "a provider got constructed" into a hard test
    failure — a real trip-wire, not a source-text grep. Runs a research-mode batch (the case
    most likely to tempt a future author into reaching for the registry) against a READY pack,
    with `enqueue_lesson_generation` stubbed so no DBOS/LLM work actually runs — this isolates
    the claim to the ADMIN ROUTE's own behavior, which is the part reachable without Docker;
    the DBOS workflow's own retrieval path is covered separately by the static check below and
    by the (Docker-gated) live integration tests."""
    def _boom(*a, **kw):
        raise AssertionError(
            "generate-batch must never construct a research provider — Tavily/Jina spend is "
            "pack-BUILD-only, not generation-time"
        )
    monkeypatch.setattr(
        "app.domains.curriculum.services.research_providers.ResearchProviderRegistry._resolve",
        staticmethod(_boom),
    )
    calls = []
    monkeypatch.setattr(
        "app.domains.curriculum.workflows.generation_workflow.enqueue_lesson_generation",
        lambda db, item, **kw: calls.append(item.id),
    )
    fw = _framework(db_session, pack="ready")
    lessons = [_lesson(db_session, fw) for _ in range(5)]

    r = _batch(client, _headers(client, _admin(db_session)), [l.id for l in lessons],
               use_research=True)
    assert r.status_code == 202, r.text
    assert len(r.json()["queued"]) == 5
    assert len(calls) == 5   # the route did real per-lesson work, it just never touched providers


def test_generation_workflow_module_never_references_the_provider_registry():
    """Belt-and-braces structural guard, same class as G8's per-door check: the DYNAMIC test
    above proves the ROUTE is clean; this proves the WORKFLOW module the route enqueues into
    has no path to the registry either, so a future addition inside the workflow (not just the
    route) is also caught."""
    import inspect
    from app.domains.curriculum.workflows import generation_workflow
    src = inspect.getsource(generation_workflow)
    assert "research_providers" not in src
    assert "ResearchProviderRegistry" not in src


# ── 5.3: partial refusal — bad lessons are skipped, good ones still generate ────────────────

def test_mixed_batch_skips_ineligible_lessons_and_still_generates_the_rest(
    client, db_session, monkeypatch,
):
    calls = []
    monkeypatch.setattr(
        "app.domains.curriculum.workflows.generation_workflow.enqueue_lesson_generation",
        lambda db, item, **kw: calls.append(item.id),
    )
    fw = _framework(db_session)
    good = _lesson(db_session, fw)
    no_source = _lesson(db_session, fw, raw_content=None)
    already_running = _lesson(db_session, fw, status=GenerationStatus.generating)

    r = _batch(client, _headers(client, _admin(db_session)),
               [good.id, no_source.id, already_running.id])
    assert r.status_code == 202, r.text
    body = r.json()

    assert [str(i) for i in body["queued"]] == [str(good.id)]
    assert calls == [good.id]   # the eligible lesson actually got enqueued, not just reported

    skipped_by_id = {s["lesson_id"]: s["reason"] for s in body["skipped"]}
    assert skipped_by_id[str(no_source.id)] == "no_source_content"
    assert skipped_by_id[str(already_running.id)] == "already_generating"

    # The batch did not abort — a bad row in the middle must not cost the good rows behind it.
    assert len(body["skipped"]) == 2


def test_unknown_lesson_id_in_a_batch_is_skipped_not_a_500(client, db_session, monkeypatch):
    calls = []
    monkeypatch.setattr(
        "app.domains.curriculum.workflows.generation_workflow.enqueue_lesson_generation",
        lambda db, item, **kw: calls.append(item.id),
    )
    fw = _framework(db_session)
    good = _lesson(db_session, fw)
    missing_id = uuid.uuid4()

    r = _batch(client, _headers(client, _admin(db_session)), [good.id, missing_id])
    assert r.status_code == 202, r.text
    body = r.json()
    assert [str(i) for i in body["queued"]] == [str(good.id)]
    skipped_by_id = {s["lesson_id"]: s["reason"] for s in body["skipped"]}
    assert skipped_by_id[str(missing_id)] == "not_found"
