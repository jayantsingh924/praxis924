# Praxis924 — F3: legacy `/admin/pool/*` routes refuse instead of silently no-op.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The contract (docs/plans/f3-legacy-pool-routes-investigation.md): the four legacy
# Markdown+quiz-YAML `/admin/pool/*` routes (export/import/import-dir/scan) used to silently
# no-op against this repo's canonical JSON content_pool/ (schema v2) — `scan` reporting
# `total_new: 0` and `import`/`import-dir` importing nothing, both looking exactly like success.
# They now refuse loudly with a coded 410 (LEGACY_POOL_ROUTE_DEPRECATED) instead, on EVERY door —
# same "per-door, not per-feature" pattern as G8 (test_research_generate_refusal.py).
#
# pool_service.py itself is untouched: its functions still back the CLI scripts
# (export_pool.py/import_pool.py/validate_pool.py) and SEED_POOL_DIR startup seeding, which this
# file does NOT exercise — only the HTTP surface is asserted here.

import io
import uuid
import zipfile

from app.core.security import get_password_hash
from app.domains.identity.models.user import ExperienceLevel, User, UserRole


def _admin(db):
    u = User(
        email=f"f3-admin-{uuid.uuid4().hex[:8]}@praxis-dev.com",
        password_hash=get_password_hash("strongPassword123!"),
        full_name="F3 Admin", experience_level=ExperienceLevel.fresher,
        target_role="Python Developer", role=UserRole.admin, is_active=True,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _headers(client, user) -> dict:
    """A real token, so `require_admin` is genuinely exercised rather than stubbed."""
    r = client.post("/api/v1/auth/token",
                    json={"email": user.email, "password": "strongPassword123!"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _assert_deprecated(r):
    assert r.status_code == 410, r.text
    assert r.json()["error"]["code"] == "LEGACY_POOL_ROUTE_DEPRECATED"


def test_pool_export_is_refused_with_410(client, db_session):
    r = client.get("/api/v1/admin/pool/export", headers=_headers(client, _admin(db_session)))
    _assert_deprecated(r)


def test_pool_scan_is_refused_with_410(client, db_session):
    """This is the "silent 0" door: previously returned 200 with total_new: 0 against a pool
    holding 152 real lessons, which read as "nothing pending" rather than "wrong format"."""
    r = client.get("/api/v1/admin/pool/scan", headers=_headers(client, _admin(db_session)))
    _assert_deprecated(r)


def test_pool_import_zip_is_refused_with_410(client, db_session):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("lesson.md", "# Title\n\nBody\n")
    buf.seek(0)
    r = client.post(
        "/api/v1/admin/pool/import",
        headers=_headers(client, _admin(db_session)),
        files={"file": ("content_pool.zip", buf.getvalue(), "application/zip")},
    )
    _assert_deprecated(r)


def test_pool_import_dir_is_refused_with_410(client, db_session):
    """The other silent-success door: previously imported nothing and returned an all-zero
    stats object rather than erroring."""
    r = client.post("/api/v1/admin/pool/import-dir", headers=_headers(client, _admin(db_session)))
    _assert_deprecated(r)


def test_ccss_sync_status_is_unaffected(client, db_session):
    """F3 must not touch the canonical JSON pool path — CCSS keeps working exactly as before."""
    r = client.get("/api/v1/admin/sync/status", headers=_headers(client, _admin(db_session)))
    assert r.status_code == 200, r.text
    body = r.json()
    assert "counts" in body and "scopes" in body


def test_all_four_pool_routes_raise_before_any_pool_service_call():
    """Structural check, same pattern as G8's per-door assertion: pin that the deprecation is a
    guard at the top of each handler, not a wrapper around still-executing legacy logic."""
    import inspect
    from app.domains.curriculum.api import admin as admin_api
    src = inspect.getsource(admin_api)
    for handler in (
        "def export_pool(", "async def import_pool_zip(",
        "def scan_pool(", "def import_pool_dir(",
    ):
        body = src.split(handler)[1].split("\n@router.")[0]
        assert "raise LegacyPoolRouteError()" in body, (
            f"{handler} does not unconditionally refuse — F3's silent-success bug would "
            f"regress if any legacy pool logic still runs on this door"
        )
