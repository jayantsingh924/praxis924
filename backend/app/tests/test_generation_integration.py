# Praxis924 — end-to-end integration tests for the durable generation pipeline.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# These are LIVE-STACK integration tests: they drive the real running API
# (FastAPI + Postgres + the DBOS durable-workflow engine + the generation queue),
# not the in-process SQLite TestClient used by the unit tests. The generation
# pipeline is a DBOS workflow that requires Postgres + a launched DBOS runtime, so
# it cannot run under the SQLite harness — it must be exercised against a real stack.
#
# They are SAFE to leave in the default suite: every test skips cleanly when the
# backend is unreachable or admin credentials are absent, so a plain `pytest` run
# with no stack up simply reports them as skipped rather than failing.
#
# Run against a running stack (ideally in dev-fallback mode, i.e. no LLM keys, so
# generation is deterministic and costs nothing):
#
#     PRAXIS924_BASE_URL=http://localhost:8000 \
#     ADMIN_EMAIL=jayantsingh924@gmail.com ADMIN_PASSWORD=... \
#     pytest app/tests/test_generation_integration.py -v -m integration
#
# Invariants asserted here hold in any mode:
#   * a lesson always produces exactly 4 sections (one per SECTION_PLAN entry);
#   * the run lifecycle reaches "generated" with a DBOS workflow id + timing;
#   * grounding chunks are persisted as citations and exposed to admin + learner;
#   * regeneration is idempotent (citations/sections are replaced, not duplicated).

import os
import time
import uuid

import pytest

httpx = pytest.importorskip("httpx", reason="httpx is required for live-stack integration tests")

BASE_URL = os.environ.get("PRAXIS924_BASE_URL", "http://localhost:8000")
API = BASE_URL.rstrip("/") + "/api/v1"
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "jayantsingh924@gmail.com")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

# Dev-fallback produces these exact counts; real-LLM mode keeps sections == 4 but
# exercise count may vary, so exercises are asserted as ">= a floor".
EXPECTED_SECTIONS = 4
MIN_EXERCISES = 3
# A real provider takes 45-170s per lesson (measured 2026-12-30); 120 failed good runs.
GENERATION_TIMEOUT_S = 360

pytestmark = pytest.mark.integration


def _backend_up() -> bool:
    try:
        r = httpx.get(BASE_URL.rstrip("/") + "/health", timeout=3.0)
        return r.status_code == 200
    except Exception:
        return False


@pytest.fixture(scope="module")
def api():
    """An authenticated httpx client for the admin API, or skip if unavailable."""
    if not _backend_up():
        pytest.skip(f"backend not reachable at {BASE_URL} — skipping live integration tests")
    if not ADMIN_PASSWORD:
        pytest.skip("ADMIN_PASSWORD not set — skipping live integration tests")

    client = httpx.Client(base_url=API, timeout=30.0)
    resp = client.post("/auth/token", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    if resp.status_code != 200:
        pytest.skip(f"admin login failed ({resp.status_code}) — skipping live integration tests")
    token = resp.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    yield client
    client.close()


@pytest.fixture(scope="module")
def framework(api):
    """A throwaway technology + framework, deleted (cascade) after the module runs."""
    tag = uuid.uuid4().hex[:8]
    tech = api.post("/admin/technologies", json={"name": f"IT Tech {tag}"})
    assert tech.status_code == 201, tech.text
    tech_id = tech.json()["id"]
    fw = api.post(f"/admin/technologies/{tech_id}/frameworks", json={"name": f"IT FW {tag}"})
    assert fw.status_code == 201, fw.text
    yield {"tech_id": tech_id, "fw_id": fw.json()["id"], "tag": tag}
    # Teardown: deleting the technology cascades to frameworks/lessons/sections/
    # exercises/runs/citations, so the test leaves no residue.
    # The API refuses (422) while a lesson is still generating, e.g. after a failed test.
    deadline = time.time() + GENERATION_TIMEOUT_S
    while True:
        resp = api.delete(f"/admin/technologies/{tech_id}")
        if resp.status_code != 422 or time.time() > deadline:
            break
        time.sleep(3)
    assert resp.status_code == 204, f"test data was not removed: {resp.text}"


def _create_lesson(api, fw_id, title, topic=""):
    resp = api.post(
        f"/admin/frameworks/{fw_id}/content",
        json={"title": title, "topic": topic, "source": {"seed": title}},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def _wait_for_generated(api, content_id, timeout=GENERATION_TIMEOUT_S):
    """Poll the run history until the latest run is terminal. Returns the run dict."""
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        runs = api.get(f"/admin/content/{content_id}/runs").json()
        if runs:
            last = runs[0]  # newest first
            if last["status"] in ("generated", "failed"):
                return last
        time.sleep(1.5)
    raise AssertionError(f"generation did not finish within {timeout}s (last={last})")


# ============================== Tests ==============================
def test_full_generation_pipeline(api, framework):
    """Enqueue generation, let the DBOS workflow run, and assert the durable outcome:
    run reaches 'generated', the lesson has 4 sections + exercises, version bumped."""
    content_id = _create_lesson(api, framework["fw_id"], "Integration: durable generation")

    resp = api.post(f"/admin/content/{content_id}/generate")
    assert resp.status_code == 202, resp.text
    assert resp.json()["generation_status"] == "generating"  # marked immediately

    run = _wait_for_generated(api, content_id)
    assert run["status"] == "generated", f"run failed: {run.get('error')}"
    assert run["workflow_id"], "run should be correlated to a DBOS workflow id"
    assert run["attempt"] == 1
    assert run["started_at"] and run["finished_at"], "run timing should be recorded"

    full = api.get(f"/admin/content/{content_id}/full").json()
    assert full["generation_status"] == "generated"
    assert full["version"] >= 2  # bumped on successful generation
    assert len(full["sections"]) == EXPECTED_SECTIONS
    section_types = {s["section_type"] for s in full["sections"]}
    assert section_types == {
        "main_explanation", "practical_explanation", "key_principles", "summary",
    }
    assert len(full["exercises"]) >= MIN_EXERCISES
    for ex in full["exercises"]:
        assert ex["question"].strip()


def test_run_history_tracks_attempts(api, framework):
    """A second generation creates a second GenerationRun (attempt 2), giving an
    auditable per-attempt history — newest first."""
    content_id = _create_lesson(api, framework["fw_id"], "Integration: run history")
    api.post(f"/admin/content/{content_id}/generate")
    _wait_for_generated(api, content_id)

    api.post(f"/admin/content/{content_id}/generate")  # regenerate
    _wait_for_generated(api, content_id)

    runs = api.get(f"/admin/content/{content_id}/runs").json()
    assert len(runs) == 2
    assert [r["attempt"] for r in runs] == [2, 1]  # newest first
    assert all(r["workflow_id"] for r in runs)
    # Distinct workflow ids per attempt.
    assert runs[0]["workflow_id"] != runs[1]["workflow_id"]


def test_citations_persisted_and_idempotent(api, framework):
    """With a dataset attached, generation persists the retrieved chunks as citations,
    exposes them to admin + learner, and regeneration replaces (not duplicates) them."""
    fw_id = framework["fw_id"]
    dataset = (
        b'[{"instruction":"What is durable execution?",'
        b'"output":"Durable execution checkpoints workflow state to a database so it resumes after a crash."},'
        b'{"instruction":"What is a workflow step?",'
        b'"output":"A step is a checkpointed unit of work; its result is persisted and not re-run on recovery."},'
        b'{"instruction":"What is a queue?",'
        b'"output":"A queue controls concurrency and durably holds enqueued workflows until a worker runs them."}]'
    )
    up = api.post(
        f"/admin/frameworks/{fw_id}/datasource",
        files={"file": ("glossary.json", dataset, "application/json")},
        data={"name": "IT Glossary"},
    )
    assert up.status_code == 201, up.text

    # Wait for the dataset to finish indexing (chunks must exist before generation).
    deadline = time.time() + 30
    while time.time() < deadline:
        sources = api.get(f"/admin/frameworks/{fw_id}/datasources").json()
        if sources and sources[0]["status"] == "ready" and sources[0]["chunk_count"] > 0:
            break
        time.sleep(1.0)
    else:
        pytest.fail("dataset did not finish indexing")

    content_id = _create_lesson(
        api, fw_id, "Integration: durable execution and steps", topic="durable execution workflow queue",
    )

    api.post(f"/admin/content/{content_id}/generate")
    run1 = _wait_for_generated(api, content_id)
    assert run1["status"] == "generated"
    assert run1["chunks_used"] >= 1

    full = api.get(f"/admin/content/{content_id}/full").json()
    citations = full["citations"]
    assert len(citations) == run1["chunks_used"] >= 1
    for c in citations:
        assert c["snippet"].strip()
        assert c["source_name"] == "IT Glossary"
        assert c["method"] in ("vector", "keyword", "fallback")
        if c["method"] == "vector":
            assert c["score"] is not None and 0.0 <= c["score"] <= 1.0

    # Learner endpoint exposes citations too, once published — and never leaks raw source.
    api.post(f"/admin/content/{content_id}/publish")
    learner = api.get(f"/content/items/{content_id}").json()
    assert len(learner["citations"]) == len(citations)
    assert "raw_content" not in learner

    # Idempotency: regenerating must replace citations, not accumulate them.
    api.post(f"/admin/content/{content_id}/generate")
    run2 = _wait_for_generated(api, content_id)
    full2 = api.get(f"/admin/content/{content_id}/full").json()
    assert len(full2["citations"]) == run2["chunks_used"]
    assert len(full2["sections"]) == EXPECTED_SECTIONS  # sections also replaced, not doubled
