# Praxis924 — unit tests for AI curriculum-designer endpoints and the Framework
# reorder bug fix. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# No LLM provider key reaches this in-process SQLite test run (Settings reads
# backend/.env, which doesn't exist here — only the repo-root .env used by Docker
# Compose does), so LLMService.available is False and every generation call takes
# its deterministic dev-fallback path. That is exactly the path CI can reliably
# assert on; live-provider behavior is verified manually (see tasks.md) since it's
# non-deterministic and requires a real key.

import pytest
from app.core.security import get_password_hash
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.integrations.ai.llm_service import LLMService, llm_service


@pytest.fixture(autouse=True)
def force_dev_fallback_llm(monkeypatch):
    monkeypatch.setattr(llm_service, "nvidia_key", "")
    monkeypatch.setattr(llm_service, "groq_key", "")
    monkeypatch.setattr(llm_service, "gemini_key", "")
    monkeypatch.setattr(llm_service, "hf_token", "")
    monkeypatch.setattr(llm_service, "provider", None)


def _make_admin(db_session, *, email="curriculum-admin@domain.com"):
    user = User(
        email=email,
        password_hash=get_password_hash("strongPassword123!"),
        full_name="Curriculum Admin",
        experience_level=ExperienceLevel.fresher,
        target_role="Python Developer",
        role=UserRole.admin,
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def _login_headers(client, email):
    resp = client.post("/api/v1/auth/token", json={"email": email, "password": "strongPassword123!"})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _make_technology(client, headers, name):
    resp = client.post("/api/v1/admin/technologies", json={"name": name}, headers=headers)
    assert resp.status_code == 201, resp.text
    return resp.json()


def _make_framework(client, headers, tech_id, name, **kwargs):
    resp = client.post(
        f"/api/v1/admin/technologies/{tech_id}/frameworks", json={"name": name, **kwargs}, headers=headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


# ============================== generate-metadata ==============================
def test_generate_metadata_dev_fallback_returns_placeholder_draft(client, db_session):
    _make_admin(db_session)
    headers = _login_headers(client, "curriculum-admin@domain.com")
    tech = _make_technology(client, headers, "Fallback Metadata Tech")
    fw = _make_framework(client, headers, tech["id"], "Path Awaiting Metadata")

    resp = client.post(
        f"/api/v1/admin/frameworks/{fw['id']}/generate-metadata",
        json={"goal": "Programming Fundamentals"},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    draft = resp.json()
    assert draft["name"] == "Programming Fundamentals"
    assert "Configure an LLM provider" in draft["description"]
    assert draft["difficulty"] is None
    assert draft["path_type"] is None


def test_generate_metadata_unknown_framework_404s(client, db_session):
    _make_admin(db_session)
    headers = _login_headers(client, "curriculum-admin@domain.com")
    resp = client.post(
        "/api/v1/admin/frameworks/00000000-0000-0000-0000-000000000000/generate-metadata",
        json={"goal": "Anything"},
        headers=headers,
    )
    assert resp.status_code == 404


# ============================== generate-curriculum ==============================
def test_generate_curriculum_dev_fallback_returns_three_level_roadmap(client, db_session):
    _make_admin(db_session)
    headers = _login_headers(client, "curriculum-admin@domain.com")
    tech = _make_technology(client, headers, "Fallback Curriculum Tech")

    resp = client.post(
        f"/api/v1/admin/technologies/{tech['id']}/generate-curriculum",
        json={"target_role": "Backend Developer"},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    paths = resp.json()["paths"]
    assert len(paths) == 3
    assert {p["learning_level"] for p in paths} == {"Foundation", "Intermediate", "Professional"}
    assert all("Configure an LLM provider" in p["description"] for p in paths)


def test_generate_curriculum_unknown_technology_404s(client, db_session):
    _make_admin(db_session)
    headers = _login_headers(client, "curriculum-admin@domain.com")
    resp = client.post(
        "/api/v1/admin/technologies/00000000-0000-0000-0000-000000000000/generate-curriculum",
        json={"target_role": "Backend Developer"},
        headers=headers,
    )
    assert resp.status_code == 404


# ============================== generate-curriculum/gaps ==============================
def test_generate_curriculum_gaps_dev_fallback_returns_empty_never_none(client, db_session):
    """Without a provider, both review dimensions must report 'no change' as an
    empty list — never omit the keys or return null, which the frontend treats
    as 'replace the draft with nothing'."""
    _make_admin(db_session)
    headers = _login_headers(client, "curriculum-admin@domain.com")
    tech = _make_technology(client, headers, "Fallback Gaps Tech")

    resp = client.post(
        f"/api/v1/admin/technologies/{tech['id']}/generate-curriculum/gaps",
        json={
            "target_role": "Backend Developer",
            "paths": [{"name": "Pointers", "learning_level": "Foundation", "description": "Pointers in C."}],
        },
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["suggestions"] == []
    assert body["revised_paths"] == []


# ============================== Framework auto-append + reorder ==============================
def test_create_framework_without_display_order_auto_appends_within_level(client, db_session):
    _make_admin(db_session)
    headers = _login_headers(client, "curriculum-admin@domain.com")
    tech = _make_technology(client, headers, "Auto Append Tech")

    fw1 = _make_framework(client, headers, tech["id"], "Path A", learning_level="Foundation")
    fw2 = _make_framework(client, headers, tech["id"], "Path B", learning_level="Foundation")
    fw3 = _make_framework(client, headers, tech["id"], "Path C", learning_level="Intermediate")

    assert fw1["display_order"] == 1
    assert fw2["display_order"] == 2
    # Different learning_level starts its own sequence.
    assert fw3["display_order"] == 1


def test_reorder_frameworks_changes_the_order_list_frameworks_returns(client, db_session):
    """Regression test for the display_order/order_index mismatch: reorder must
    change the order `GET .../frameworks` (and therefore the admin/learner UI)
    actually shows, not just an unrelated column."""
    _make_admin(db_session)
    headers = _login_headers(client, "curriculum-admin@domain.com")
    tech = _make_technology(client, headers, "Reorder Tech")

    fw1 = _make_framework(client, headers, tech["id"], "First", learning_level="Foundation")
    fw2 = _make_framework(client, headers, tech["id"], "Second", learning_level="Foundation")
    fw3 = _make_framework(client, headers, tech["id"], "Third", learning_level="Foundation")

    before = client.get(f"/api/v1/admin/technologies/{tech['id']}/frameworks", headers=headers).json()
    assert [f["name"] for f in before] == ["First", "Second", "Third"]

    # Move "Third" to the front.
    resp = client.patch(
        f"/api/v1/admin/technologies/{tech['id']}/frameworks/reorder",
        json={"order": [fw3["id"], fw1["id"], fw2["id"]]},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    assert [f["name"] for f in resp.json()] == ["Third", "First", "Second"]

    after = client.get(f"/api/v1/admin/technologies/{tech['id']}/frameworks", headers=headers).json()
    assert [f["name"] for f in after] == ["Third", "First", "Second"]
    assert [f["display_order"] for f in after] == [1, 2, 3]


def test_reorder_frameworks_keeps_display_order_scoped_per_level(client, db_session):
    """Reordering must not merge separate learning_level display_order sequences
    into one global counter — each level keeps its own 1..N numbering."""
    _make_admin(db_session)
    headers = _login_headers(client, "curriculum-admin@domain.com")
    tech = _make_technology(client, headers, "Reorder Levels Tech")

    fw1 = _make_framework(client, headers, tech["id"], "F1", learning_level="Foundation")
    fw2 = _make_framework(client, headers, tech["id"], "F2", learning_level="Foundation")
    fw3 = _make_framework(client, headers, tech["id"], "I1", learning_level="Intermediate")

    resp = client.patch(
        f"/api/v1/admin/technologies/{tech['id']}/frameworks/reorder",
        json={"order": [fw2["id"], fw1["id"], fw3["id"]]},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text

    after = client.get(f"/api/v1/admin/technologies/{tech['id']}/frameworks", headers=headers).json()
    by_name = {f["name"]: f for f in after}
    assert by_name["F2"]["display_order"] == 1
    assert by_name["F1"]["display_order"] == 2
    assert by_name["I1"]["display_order"] == 1  # own sequence, unaffected by Foundation's


# ============================== LLMService mapping (no HTTP, no DB) ==============================
def test_map_roadmap_paths_joins_learning_outcomes_list_and_maps_prompt_keys():
    """Pure unit test of the raw-LLM-JSON -> stable-draft-shape mapping: the prompt
    asks the LLM for `duration`/`type`/`learning_outcomes` (list); the stable draft
    schema (and DB) use `estimated_duration`/`path_type`/`learning_outcome` (str)."""
    svc = LLMService()
    raw = [{
        "name": "Core Python",
        "description": "Intermediate Python.",
        "learning_outcomes": ["Write idiomatic Python", "Use comprehensions"],
        "duration": "6 Hours",
        "difficulty": "intermediate",  # deliberately wrong case, must still coerce
        "type": "core_language",
        "icon": "🐍",
        "display_order": 2,
        "learning_level": "foundation",  # deliberately wrong case, must still coerce
    }]
    mapped = svc._map_roadmap_paths(raw)
    assert len(mapped) == 1
    path = mapped[0]
    assert path["estimated_duration"] == "6 Hours"
    assert path["learning_outcome"] == "Write idiomatic Python; Use comprehensions"
    assert path["difficulty"] == "Intermediate"
    assert path["path_type"] == "core_language"
    assert path["learning_level"] == "Foundation"


def test_map_roadmap_paths_skips_non_dict_entries():
    svc = LLMService()
    mapped = svc._map_roadmap_paths(["not a dict", {"name": "Valid Path"}, None])
    assert len(mapped) == 1
    assert mapped[0]["name"] == "Valid Path"


def test_coerce_enum_value_never_raises_on_bad_input():
    from app.domains.curriculum.models.content import DifficultyLevel
    svc = LLMService()
    assert svc._coerce_enum_value("not-a-real-difficulty", DifficultyLevel) is None
    assert svc._coerce_enum_value(None, DifficultyLevel) is None
    assert svc._coerce_enum_value(123, DifficultyLevel) is None
    assert svc._coerce_enum_value("beginner", DifficultyLevel) == "Beginner"
