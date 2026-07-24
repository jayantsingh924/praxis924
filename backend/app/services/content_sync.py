# Praxis924 — CCSS Diff Engine (ADR 0016).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
#
# The directional difference between the canonical content_pool (Git = source of truth) and the
# working database. Hashes are DERIVED and computed on demand (no stored column): both sides run
# through the shared canonical serializer + content_hash, so a lesson is `in_sync` iff its content
# is identical on both sides. Foundation for the notification badge, preview, and both sync
# directions — one diff, many consumers.

import hashlib
import json
import os

from app.models.content import ContentItem, Domain, Framework, Technology
from app.services.content_hash import canonical_lesson_hash
from app.services.content_serialization import serialize_db_lesson
from app.services.pool_service import default_pool_dir


def _load(base: str, name: str):
    with open(os.path.join(base, name), encoding="utf-8") as fh:
        return json.load(fh)


def list_pool_scopes(pool_dir: str | None = None) -> list:
    """Every (tech_slug, domain_slug) present in the pool (has a manifest.json)."""
    pool_dir = pool_dir or default_pool_dir()
    scopes = []
    if not os.path.isdir(pool_dir):
        return scopes
    for tech in sorted(os.listdir(pool_dir)):
        tdir = os.path.join(pool_dir, tech)
        if not os.path.isdir(tdir):
            continue
        for dom in sorted(os.listdir(tdir)):
            if os.path.isfile(os.path.join(tdir, dom, "manifest.json")):
                scopes.append((tech, dom))
    return scopes


def _pool_hashes(pool_dir: str, tech: str, dom: str) -> dict:
    """{(path_slug, lesson_slug): content_hash} from the on-disk pool JSON (v1 flat or v2 nested)."""
    base = os.path.join(pool_dir, tech, dom)
    if not os.path.isfile(os.path.join(base, "manifest.json")):
        return {}
    sv = _load(base, "manifest.json").get("schema_version", 1)
    lessons = _load(base, "lessons.json")
    sections = _load(base, "sections.json")
    exercises = _load(base, "exercises.json")
    out = {}
    for path_slug, lst in lessons.items():
        for lj in lst:
            ls = lj["slug"]
            if sv >= 2:
                secs = sections.get(path_slug, {}).get(ls, [])
                exs = exercises.get(path_slug, {}).get(ls, [])
            else:
                secs = sections.get(ls, [])
                exs = exercises.get(ls, [])
            out[(path_slug, ls)] = canonical_lesson_hash(lj, secs, exs)
    return out


def _db_hashes(db, tech: str, dom: str) -> dict:
    """{(path_slug, lesson_slug): content_hash} from the DB for a scope."""
    t = db.query(Technology).filter(Technology.slug == tech, Technology.deleted_at.is_(None)).first()
    if not t:
        return {}
    d = db.query(Domain).filter(
        Domain.slug == dom, Domain.technology_id == t.id, Domain.deleted_at.is_(None)
    ).first()
    if not d:
        return {}
    out = {}
    for fw in db.query(Framework).filter(
        Framework.domain_id == d.id, Framework.deleted_at.is_(None)
    ).all():
        for l in db.query(ContentItem).filter(
            ContentItem.framework_id == fw.id, ContentItem.deleted_at.is_(None)
        ).all():
            ld, secs, exs = serialize_db_lesson(db, l)
            out[(fw.slug, l.slug)] = canonical_lesson_hash(ld, secs, exs)
    return out


# Backend decides the action + selectability for every state so no client re-derives them
# (Developer Contract invariant 2). pool_ahead -> pull to DB; db_ahead -> push to pool;
# diverged -> both sides changed, needs a human direction, so not bulk-selectable in v1.
_STATE_POLICY = {
    "pool_ahead": {"recommended_action": "sync_to_db", "selectable": True},
    "db_ahead": {"recommended_action": "sync_to_pool", "selectable": True},
    "diverged": {"recommended_action": "manual_review", "selectable": False},
}


def _revision(hashes: dict) -> str:
    """A cheap aggregate revision of a set of per-lesson hashes (order-independent)."""
    blob = "".join(h for _k, h in sorted(hashes.items()))
    return hashlib.sha256(blob.encode()).hexdigest()[:12] if hashes else "empty"


def diff_scope(db, tech: str, dom: str, pool_dir: str | None = None) -> dict:
    """Directional diff for one `tech/domain`. States per lesson:
    in_sync (both, equal) · pool_ahead (pool only) · db_ahead (DB only) · diverged (both, differ —
    v1 has no baseline, so the human picks the direction; v2 resolves via a synced_hash)."""
    pool_dir = pool_dir or default_pool_dir()
    pool = _pool_hashes(pool_dir, tech, dom)
    dbh = _db_hashes(db, tech, dom)
    counts = {"in_sync": 0, "pool_ahead": 0, "db_ahead": 0, "diverged": 0}
    artifacts = []
    for key in sorted(set(pool) | set(dbh)):
        p, d = pool.get(key), dbh.get(key)
        if p and d:
            state = "in_sync" if p == d else "diverged"
        elif p:
            state = "pool_ahead"
        else:
            state = "db_ahead"
        counts[state] += 1
        if state != "in_sync":
            artifacts.append({"kind": "lesson", "path": key[0], "slug": key[1], "state": state,
                              **_STATE_POLICY[state]})
    return {
        "scope": f"{tech}/{dom}",
        "summary": counts,
        "pool_revision": _revision(pool),
        "db_revision": _revision(dbh),
        "artifacts": artifacts,
    }


def status(db, pool_dir: str | None = None) -> dict:
    """Overall directional sync status across every scope in the pool — the badge source."""
    pool_dir = pool_dir or default_pool_dir()
    total = {"in_sync": 0, "pool_ahead": 0, "db_ahead": 0, "diverged": 0}
    scopes = []
    for tech, dom in list_pool_scopes(pool_dir):
        d = diff_scope(db, tech, dom, pool_dir)
        for k in total:
            total[k] += d["summary"][k]
        scopes.append({"scope": d["scope"], "summary": d["summary"]})
    synced = total["pool_ahead"] == 0 and total["db_ahead"] == 0 and total["diverged"] == 0
    return {
        "synced": synced,
        "counts": total,
        "last_sync_at": None,   # Slice 3: sourced from the sync_runs history table
        "scopes": scopes,
    }
