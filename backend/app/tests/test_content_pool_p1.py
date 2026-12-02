# Praxis924 — P1 8.6: `import_content_pool`'s unsafe "published" default is never relied on
# by any API-reachable caller.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# 8.3 (diverged state) is already thoroughly covered by test_content_sync.py's
# test_diverged / test_diverged_is_not_bulk_selectable — nothing new needed there.
#
# `import_content_pool(db, dir, *, status="published", ...)`'s own default is documented
# (audit finding F5) as unsafe-by-default; Contract §5 ("sync never publishes") holds ONLY
# because every caller that matters overrides it. This file pins exactly which callers do,
# and asserts the two that are safe by construction rather than by convention:
#   - `apply_pull`'s OWN function signature defaults to "draft" (not just its caller's habit)
#   - `POST /admin/sync/pull`'s payload-driven status ALSO falls back to "draft" when omitted
# The bare CLI script (`app/scripts/import_content_pool.py --status`, default "published") is
# the pre-existing, already-documented F5 gap — a manual operator tool, not API-reachable, and
# NOT being changed here (out of scope: this task fixes bugs found in THIS pass, not F5).

import inspect

from app.domains.curriculum.services import content_sync


def test_apply_pull_itself_defaults_to_draft():
    """Safety lives in apply_pull's OWN signature, not merely in how it happens to be called
    today — a future caller that forgets to pass `status` still gets the safe default."""
    sig = inspect.signature(content_sync.apply_pull)
    assert sig.parameters["status"].default == "draft"


def test_sync_pull_route_defaults_to_draft_when_status_omitted():
    """The one API-reachable caller that lets an admin choose 'published' explicitly (a
    documented, intentional pull-and-publish action) still falls back to 'draft' when the
    request omits `status` entirely."""
    from app.domains.curriculum.api import admin as admin_api
    src = inspect.getsource(admin_api.sync_pull)
    assert 'payload.get("status", "draft")' in src, (
        "the /sync/pull route must default to 'draft' when the request omits `status` — "
        "an unguarded payload.get(\"status\") with no default would let a malformed or "
        "legacy client silently publish on pull"
    )


def test_ci_content_gate_imports_as_draft():
    from app.scripts import ci_content_gate
    src = inspect.getsource(ci_content_gate)
    assert 'import_content_pool(db, f"{pool_dir}/{tech}/{dom}", status="draft")' in src
