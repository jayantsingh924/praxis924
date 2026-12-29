# Praxis924 — live-stack integration test for learner progress tracking.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Skips cleanly when the backend is unreachable or admin credentials are absent.
#     PRAXIS924_BASE_URL=http://localhost:8000 ADMIN_PASSWORD=... \
#       pytest app/tests/test_progress_integration.py -v -m integration

import os
import pytest

httpx = pytest.importorskip("httpx", reason="httpx required for live-stack tests")

BASE_URL = os.environ.get("PRAXIS924_BASE_URL", "http://localhost:8000")
API = BASE_URL.rstrip("/") + "/api/v1"
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "jayantsingh924@gmail.com")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

pytestmark = pytest.mark.integration


def _token(client):
    r = client.post(f"{API}/auth/token", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    r.raise_for_status()
    return r.json()["access_token"]


def _path_ids(domains):
    """Learning-path ids from the learner projection's domain tree (nested children included)."""
    for d in domains:
        for p in d.get("paths", []):
            yield p["id"]
        yield from _path_ids(d.get("children", []))


def _first_published_lesson(client, headers):
    # The flat `/technologies/{slug}/frameworks` list was removed; the learner projection
    # (`/technologies/{slug}/domains`) is the only technology -> path read now.
    techs = client.get(f"{API}/content/technologies", headers=headers).json()
    for t in techs:
        tree = client.get(f"{API}/content/technologies/{t['slug']}/domains", headers=headers).json()
        for path_id in _path_ids(tree.get("domains", [])):
            items = client.get(f"{API}/content/frameworks/{path_id}/items", headers=headers).json()
            if items:
                return items[0]["id"]
    return None


def test_progress_mark_complete_updates_summary():
    if not ADMIN_PASSWORD:
        pytest.skip("ADMIN_PASSWORD not set")
    try:
        with httpx.Client(timeout=15) as client:
            headers = {"Authorization": f"Bearer {_token(client)}"}
            lesson_id = _first_published_lesson(client, headers)
            if not lesson_id:
                pytest.skip("no published lessons to test against")

            before = client.get(f"{API}/progress/summary", headers=headers).json()
            client.post(f"{API}/progress/lessons/{lesson_id}/complete",
                        headers=headers, json={"completed": True}).raise_for_status()

            completed = client.get(f"{API}/progress/lessons/completed", headers=headers).json()
            assert lesson_id in completed

            after = client.get(f"{API}/progress/summary", headers=headers).json()
            assert after["lessons_completed"] >= max(1, before["lessons_completed"])
            assert after["completion_pct"] >= before["completion_pct"]
    except (httpx.ConnectError, httpx.ConnectTimeout):
        pytest.skip("backend not reachable")
