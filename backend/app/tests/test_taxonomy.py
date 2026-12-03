# Praxis924 — tests for taxonomy classification: seed idempotency, lookup-first
# (zero-LLM) hits, LLM-fallback with parent resolution, admin-approved write-back,
# the classify endpoint, and the Technology/Framework isolation invariant.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import ast
import os

import pytest

from app.core.security import get_password_hash
from app.domains.curriculum.models.content import TaxonomyEntry, Technology
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.curriculum.services import taxonomy_service


def _make_user(db_session, *, email, role=UserRole.user):
    user = User(
        email=email, password_hash=get_password_hash("strongPassword123!"),
        full_name="U", experience_level=ExperienceLevel.fresher,
        target_role="Python Developer", role=role, is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    return user


def _login_headers(client, email):
    resp = client.post("/api/v1/auth/token", json={"email": email, "password": "strongPassword123!"})
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


# ------------------------------ seeding ------------------------------
def test_seed_is_idempotent(db_session):
    first = taxonomy_service.seed_taxonomy(db_session)
    assert first > 0
    # FastAPI seeded as a framework nested under Python.
    fastapi = db_session.query(TaxonomyEntry).filter(TaxonomyEntry.name == "FastAPI").first()
    python = db_session.query(TaxonomyEntry).filter(TaxonomyEntry.name == "Python").first()
    assert fastapi.kind == "framework"
    assert fastapi.parent_id == python.id

    second = taxonomy_service.seed_taxonomy(db_session)
    assert second == 0  # nothing new inserted on a re-run


# ------------------------------ lookup ------------------------------
def test_lookup_hit_by_name_makes_no_llm_call(db_session, monkeypatch):
    taxonomy_service.seed_taxonomy(db_session)

    def _boom(**_kw):
        raise AssertionError("LLM must not be called on a table hit")

    monkeypatch.setattr(taxonomy_service.llm_service, "classify_technology", _boom)
    result = taxonomy_service.classify(db_session, name="FastAPI", existing_names=[])
    assert result.source == "table"
    assert result.kind == "framework"
    assert result.parent_name == "Python"
    assert result.confidence == 1.0


def test_lookup_hit_by_alias(db_session, monkeypatch):
    taxonomy_service.seed_taxonomy(db_session)
    monkeypatch.setattr(
        taxonomy_service.llm_service, "classify_technology",
        lambda **_kw: (_ for _ in ()).throw(AssertionError("alias hit must skip LLM")),
    )
    # "reactjs" is an alias of React.
    result = taxonomy_service.classify(db_session, name="reactjs", existing_names=[])
    assert result.source == "table"
    assert result.kind == "framework"
    assert result.parent_name == "JavaScript"


def test_llm_fallback_resolves_parent_on_miss(db_session, monkeypatch):
    taxonomy_service.seed_taxonomy(db_session)
    monkeypatch.setattr(
        taxonomy_service.llm_service, "classify_technology",
        lambda **_kw: {"kind": "framework", "parent_name": "Python", "confidence": 0.8, "reason": "web fw"},
    )
    result = taxonomy_service.classify(db_session, name="Sanic", existing_names=[])
    assert result.source == "llm"
    assert result.kind == "framework"
    assert result.parent_name == "Python"  # resolved to a real taxonomy entry
    assert result.confidence == pytest.approx(0.8)


def test_llm_fallback_drops_unresolvable_parent(db_session, monkeypatch):
    taxonomy_service.seed_taxonomy(db_session)
    monkeypatch.setattr(
        taxonomy_service.llm_service, "classify_technology",
        lambda **_kw: {"kind": "framework", "parent_name": "Nonexistent", "confidence": 0.5, "reason": "?"},
    )
    result = taxonomy_service.classify(db_session, name="Whatever", existing_names=[])
    assert result.parent_name is None  # unknown parent isn't fabricated


def test_no_provider_advises_nothing(db_session, monkeypatch):
    taxonomy_service.seed_taxonomy(db_session)
    monkeypatch.setattr(taxonomy_service.llm_service, "classify_technology", lambda **_kw: None)
    result = taxonomy_service.classify(db_session, name="Brand New Thing", existing_names=[])
    assert result.source == "none"
    assert result.kind == "technology"


# ------------------------------ write-back ------------------------------
def test_write_back_makes_later_lookup_free(db_session, monkeypatch):
    taxonomy_service.seed_taxonomy(db_session)
    taxonomy_service.approve(db_session, name="Sanic", kind="framework", parent_name="Python")

    def _boom(**_kw):
        raise AssertionError("approved entry must be a table hit, no LLM")

    monkeypatch.setattr(taxonomy_service.llm_service, "classify_technology", _boom)
    result = taxonomy_service.classify(db_session, name="Sanic", existing_names=[])
    assert result.source == "table"
    assert result.parent_name == "Python"
    entry = db_session.query(TaxonomyEntry).filter(TaxonomyEntry.name == "Sanic").first()
    assert entry.source == "ai_approved"


# ------------------------------ isolation ------------------------------
def test_taxonomy_service_does_not_import_catalog_tables():
    path = os.path.join(os.path.dirname(taxonomy_service.__file__), "taxonomy_service.py")
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
    assert "Technology" not in imported
    assert "Framework" not in imported


# ------------------------------ endpoint ------------------------------
def test_classify_endpoint_creates_no_technology(client, db_session, monkeypatch):
    _make_user(db_session, email="tax-admin@x.com", role=UserRole.admin)
    headers = _login_headers(client, "tax-admin@x.com")
    taxonomy_service.seed_taxonomy(db_session)
    before = db_session.query(Technology).count()

    resp = client.post(
        "/api/v1/admin/technologies/classify",
        json={"name": "FastAPI"}, headers=headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["kind"] == "framework"
    assert body["suggest_framework"] is True
    assert db_session.query(Technology).count() == before  # created nothing


def test_classify_endpoint_requires_admin(client, db_session):
    _make_user(db_session, email="tax-user@x.com", role=UserRole.user)
    headers = _login_headers(client, "tax-user@x.com")
    resp = client.post(
        "/api/v1/admin/technologies/classify",
        json={"name": "FastAPI"}, headers=headers,
    )
    assert resp.status_code == 403
