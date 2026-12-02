# Praxis924 — admin Domain API tests (content-domain-hierarchy, Phase 2 SWITCH).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""HTTP-level coverage of the Domain CRUD endpoints, the D9 branch-XOR-leaf rule,
domain-scoped framework creation, and the R5 move endpoints. Admin-guarded."""
import uuid

from app.core.security import get_password_hash
from app.domains.identity.models.user import ExperienceLevel, User, UserRole

API = "/api/v1/admin"


def _admin(db_session, email):
    u = User(
        email=email, password_hash=get_password_hash("strongPassword123!"),
        full_name="A", experience_level=ExperienceLevel.fresher,
        target_role="Dev", role=UserRole.admin, is_active=True,
    )
    db_session.add(u)
    db_session.commit()
    return u


def _headers(client, email):
    r = client.post("/api/v1/auth/token", json={"email": email, "password": "strongPassword123!"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _tech(client, h, slug):
    r = client.post(f"{API}/technologies", json={"name": f"Py {slug}", "slug": f"py-{slug}"}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_domain_crud_and_tree(client, db_session):
    e = f"a-{uuid.uuid4().hex[:6]}@x.com"
    _admin(db_session, e)
    h = _headers(client, e)
    tech_id = _tech(client, h, uuid.uuid4().hex[:6])

    # create top-level
    r = client.post(f"{API}/technologies/{tech_id}/domains", json={"name": "Web", "kind": "specialization"}, headers=h)
    assert r.status_code == 201, r.text
    web = r.json()
    assert web["parent_domain_id"] is None and web["slug"] == "web" and web["kind"] == "specialization"

    # sub-domain
    r = client.post(f"{API}/domains/{web['id']}/domains", json={"name": "APIs"}, headers=h)
    assert r.status_code == 201, r.text
    assert r.json()["parent_domain_id"] == web["id"]

    # list top-level + children
    r = client.get(f"{API}/technologies/{tech_id}/domains", headers=h)
    assert r.status_code == 200 and [d["name"] for d in r.json()] == ["Web"]
    r = client.get(f"{API}/domains/{web['id']}/children", headers=h)
    assert [d["name"] for d in r.json()] == ["APIs"]


def test_d9_rejections_via_api(client, db_session):
    e = f"a-{uuid.uuid4().hex[:6]}@x.com"
    _admin(db_session, e)
    h = _headers(client, e)
    tech_id = _tech(client, h, uuid.uuid4().hex[:6])

    # branch (has sub-domain) cannot take a learning path
    r = client.post(f"{API}/technologies/{tech_id}/domains", json={"name": "Data"}, headers=h)
    branch = r.json()
    client.post(f"{API}/domains/{branch['id']}/domains", json={"name": "ML"}, headers=h)
    r = client.post(f"{API}/domains/{branch['id']}/frameworks", json={"name": "Pandas"}, headers=h)
    assert r.status_code == 422, r.text

    # leaf (has a learning path) cannot take a sub-domain
    r = client.post(f"{API}/technologies/{tech_id}/domains", json={"name": "Automation"}, headers=h)
    leaf = r.json()
    r = client.post(f"{API}/domains/{leaf['id']}/frameworks", json={"name": "Scripting"}, headers=h)
    assert r.status_code == 201, r.text
    r = client.post(f"{API}/domains/{leaf['id']}/domains", json={"name": "Nope"}, headers=h)
    assert r.status_code == 422, r.text


def test_framework_under_domain_and_move(client, db_session):
    e = f"a-{uuid.uuid4().hex[:6]}@x.com"
    _admin(db_session, e)
    h = _headers(client, e)
    tech_id = _tech(client, h, uuid.uuid4().hex[:6])

    src = client.post(f"{API}/technologies/{tech_id}/domains", json={"name": "Web"}, headers=h).json()
    dst = client.post(f"{API}/technologies/{tech_id}/domains", json={"name": "Backend"}, headers=h).json()
    fw = client.post(f"{API}/domains/{src['id']}/frameworks", json={"name": "FastAPI"}, headers=h).json()
    assert fw["domain_id"] == src["id"]
    assert fw["technology_id"] == tech_id and fw["domain_name"] == "Web"

    # move to the other domain
    r = client.post(f"{API}/frameworks/{fw['id']}/move", json={"new_domain_id": dst["id"]}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["domain_id"] == dst["id"] and r.json()["domain_name"] == "Backend"

    # source now empty, destination holds it
    assert client.get(f"{API}/domains/{src['id']}/frameworks", headers=h).json() == []
    dst_fws = client.get(f"{API}/domains/{dst['id']}/frameworks", headers=h).json()
    assert [f["name"] for f in dst_fws] == ["FastAPI"]


def test_domain_endpoints_are_admin_only(client, db_session):
    e = f"u-{uuid.uuid4().hex[:6]}@x.com"
    u = User(
        email=e, password_hash=get_password_hash("strongPassword123!"),
        full_name="U", experience_level=ExperienceLevel.fresher,
        target_role="Dev", role=UserRole.user, is_active=True,
    )
    db_session.add(u)
    db_session.commit()
    h = _headers(client, e)
    r = client.get(f"{API}/technologies/{uuid.uuid4()}/domains", headers=h)
    assert r.status_code == 403, r.text
