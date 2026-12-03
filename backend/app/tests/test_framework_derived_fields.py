# Praxis924 — FrameworkOut derived-field regression tests (Phase 3, C2).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The technology link is no longer a column on Framework — the contract migration
dropped it, and a framework reaches its technology via `framework.domain.technology`.
`FrameworkOut` keeps `technology_id` as a *derived* field alongside `domain_name` /
`technology_name`, populated by `FrameworkOut.from_framework()`.

(Worded to avoid the literal attribute path: `test_no_framework_technology_id_references`
guards the whole tree against it, prose included, and that guard is worth more than the
convenience of writing it out here.)

Routes that returned the raw ORM object serialized all three as null, which rendered the
admin breadcrumb as `/admin/technologies/undefined`. These tests pin every route that
returns a FrameworkOut to the derived-field contract so the regression cannot come back.
"""
import uuid

from app.core.security import get_password_hash
from app.domains.identity.models.user import ExperienceLevel, User, UserRole

ADMIN_API = "/api/v1/admin"
CONTENT_API = "/api/v1/content"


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


def _assert_derived(fw: dict, *, tech_id: str, tech_name: str, domain_name: str):
    """Every FrameworkOut must carry the full derived breadcrumb triple."""
    assert fw["technology_id"] == tech_id, f"technology_id not derived: {fw}"
    assert fw["technology_name"] == tech_name, f"technology_name not derived: {fw}"
    assert fw["domain_name"] == domain_name, f"domain_name not derived: {fw}"
    assert fw["domain_id"] is not None


def _fixture(client, h, tag):
    """A technology -> domain -> framework chain."""
    r = client.post(
        f"{ADMIN_API}/technologies",
        json={"name": f"Tech {tag}", "slug": f"tech-{tag}"}, headers=h,
    )
    assert r.status_code == 201, r.text
    tech = r.json()

    r = client.post(
        f"{ADMIN_API}/technologies/{tech['id']}/domains",
        json={"name": "Web", "kind": "specialization"}, headers=h,
    )
    assert r.status_code == 201, r.text
    domain = r.json()

    r = client.post(
        f"{ADMIN_API}/domains/{domain['id']}/frameworks",
        json={"name": "Django"}, headers=h,
    )
    assert r.status_code == 201, r.text
    return tech, domain, r.json()


def test_admin_framework_reads_derive_breadcrumb_fields(client, db_session):
    e = f"a-{uuid.uuid4().hex[:6]}@x.com"
    _admin(db_session, e)
    h = _headers(client, e)
    tech, domain, fw = _fixture(client, h, uuid.uuid4().hex[:6])
    expect = dict(tech_id=tech["id"], tech_name=tech["name"], domain_name=domain["name"])

    # GET /admin/frameworks/{id} — the route the admin breadcrumb reads.
    r = client.get(f"{ADMIN_API}/frameworks/{fw['id']}", headers=h)
    assert r.status_code == 200, r.text
    _assert_derived(r.json(), **expect)

    # GET /admin/technologies/{id}/frameworks — the technology-wide list.
    r = client.get(f"{ADMIN_API}/technologies/{tech['id']}/frameworks", headers=h)
    assert r.status_code == 200, r.text
    assert len(r.json()) == 1
    _assert_derived(r.json()[0], **expect)

    # PATCH /admin/frameworks/{id} — the update response feeds the same UI.
    r = client.patch(f"{ADMIN_API}/frameworks/{fw['id']}", json={"name": "Django 5"}, headers=h)
    assert r.status_code == 200, r.text
    _assert_derived(r.json(), **expect)

    # GET /admin/domains/{id}/frameworks — already correct before C2; pinned here too.
    r = client.get(f"{ADMIN_API}/domains/{domain['id']}/frameworks", headers=h)
    assert r.status_code == 200, r.text
    _assert_derived(r.json()[0], **expect)


def test_learner_framework_reads_derive_breadcrumb_fields(client, db_session):
    e = f"a-{uuid.uuid4().hex[:6]}@x.com"
    _admin(db_session, e)
    h = _headers(client, e)
    tech, domain, fw = _fixture(client, h, uuid.uuid4().hex[:6])
    expect = dict(tech_id=tech["id"], tech_name=tech["name"], domain_name=domain["name"])

    # Learner routes are unauthenticated-friendly and were never covered by
    # from_framework — Phase 3b learner browse depends on these fields.
    # (The flat GET /technologies/{slug}/frameworks was retired 2026-07-26 — it skipped the
    # Domain tier; the remaining learner read of FrameworkOut is the by-id route below.)
    r = client.get(f"{CONTENT_API}/frameworks/{fw['id']}")
    assert r.status_code == 200, r.text
    _assert_derived(r.json(), **expect)


def test_framework_move_updates_derived_domain(client, db_session):
    """Moving a framework must re-derive domain_name — a stale breadcrumb after a
    move is exactly the bug class C2 exists to close."""
    e = f"a-{uuid.uuid4().hex[:6]}@x.com"
    _admin(db_session, e)
    h = _headers(client, e)
    tech, domain, fw = _fixture(client, h, uuid.uuid4().hex[:6])

    r = client.post(
        f"{ADMIN_API}/technologies/{tech['id']}/domains",
        json={"name": "Data", "kind": "specialization"}, headers=h,
    )
    assert r.status_code == 201, r.text
    data_domain = r.json()

    r = client.post(
        f"{ADMIN_API}/frameworks/{fw['id']}/move",
        json={"new_domain_id": data_domain["id"]}, headers=h,
    )
    assert r.status_code == 200, r.text
    _assert_derived(
        r.json(), tech_id=tech["id"], tech_name=tech["name"], domain_name="Data",
    )

    # ...and the read route agrees, not just the move response.
    r = client.get(f"{ADMIN_API}/frameworks/{fw['id']}", headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["domain_name"] == "Data"
