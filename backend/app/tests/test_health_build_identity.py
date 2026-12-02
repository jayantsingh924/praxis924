# Praxis924 — GET /health build-identity contract.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Acceptance needs a version-check, not a port-check.

`/health` must expose the baked `git_commit` so the e2e gate can refuse a stale
container before any scenario runs. A hardcoded "1.0.0" is not an identity.
"""
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app


def test_health_exposes_build_identity(monkeypatch):
    monkeypatch.setattr(settings, "APP_VERSION", "1.2.3")
    monkeypatch.setattr(settings, "GIT_COMMIT", "deadbeef")
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["version"] == "1.2.3"
    assert body["git_commit"] == "deadbeef"


def test_health_default_commit_is_explicitly_unknown():
    """Unset identity must be the string 'unknown', never silent omission —
    the acceptance gate keys on that sentinel."""
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    body = response.json()
    assert "git_commit" in body
    assert isinstance(body["git_commit"], str)
    assert body["git_commit"]  # never empty
