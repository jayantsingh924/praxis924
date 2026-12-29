# Praxis924 — CCSS Diff Engine (ADR 0016).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The directional difference between the canonical content_pool (Git = source of truth) and the
# working database. Hashes are DERIVED and computed on demand (no stored column): both sides run
# through the shared canonical serializer + content_hash, so a lesson is `in_sync` iff its content
# is identical on both sides. Foundation for the notification badge, preview, and both sync
# directions — one diff, many consumers.

import hashlib
import json
import os
import time
from datetime import datetime, timezone

from app.domains.curriculum.models.content import ContentItem, Domain, Framework, Technology
from app.domains.curriculum.services.content_hash import canonical_lesson_hash
from app.domains.curriculum.services.content_serialization import serialize_db_lesson
from app.domains.curriculum.services.pool_service import default_pool_dir


def _load(base: str, name: str):
    with open(os.path.join(base, name), encoding="utf-8") as fh:
        return json.load(fh)


def list_pool_scopes(pool_dir: str | None = None) -> list:
    """Every (tech_slug, domain_slug) present in the pool (has a manifest.json).

    ⚠️ Means EXACTLY "the scopes the pool ships" — do not widen it to include DB-only scopes.
    `ci_content_gate` depends on that meaning: it builds a scratch DB *from* the pool and asserts a
    100% round-trip, which is a statement about the artifact a PR ships. Reporting wants the union
    instead; that is `list_all_scopes` below."""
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


def list_db_scopes(db) -> list:
    """Every (tech_slug, domain_slug) that actually holds lessons in the DB.

    Filters mirror `_db_hashes` exactly (live technology + domain + framework + lesson). If the two
    ever disagree about what "exists", a scope would be enumerated and then diff to nothing — or
    worse, be skipped while holding content."""
    rows = (
        db.query(Technology.slug, Domain.slug)
        .join(Domain, Domain.technology_id == Technology.id)
        .join(Framework, Framework.domain_id == Domain.id)
        .join(ContentItem, ContentItem.framework_id == Framework.id)
        .filter(
            Technology.deleted_at.is_(None),
            Domain.deleted_at.is_(None),
            Framework.deleted_at.is_(None),
            ContentItem.deleted_at.is_(None),
        )
        .distinct()
        .all()
    )
    return [(t, d) for t, d in rows]


def list_all_scopes(db, pool_dir: str | None = None) -> list:
    """Pool ∪ DB — the comparison set for REPORTING (audit finding F1).

    Reporting used to enumerate the pool alone, so a technology/domain that existed only in the DB
    was never diffed: not `db_ahead`, just absent. Measured on 2026-08-13, that hid 200 of 352 live
    lessons while the badge reported "147 in_sync · 5 diverged" — a partial count with nothing
    saying so."""
    pool_dir = pool_dir or default_pool_dir()
    return sorted(set(list_pool_scopes(pool_dir)) | set(list_db_scopes(db)))


def _pool_hashes(pool_dir: str, tech: str, dom: str) -> dict:
    """{(path_slug, lesson_slug): content_hash} from the on-disk pool JSON (v1 flat or v2 nested)."""
    base = os.path.join(pool_dir, tech, dom)
    if not os.path.isfile(os.path.join(base, "manifest.json")):
        return {}
    sv = _load(base, "manifest.json").get("schema_version", 1)
    lessons = _load(base, "lessons.json")
    sections = _load(base, "sections.json")
    exercises = _load(base, "exercises.json")
    from app.domains.curriculum.services.content_order import pool_ranks

    out = {}
    for path_slug, lst in lessons.items():
        # Hash the order the importer STORES (ties broken), not the raw pool value.
        for lj, rank in zip(lst, pool_ranks(lst)):
            lj = {**lj, "order_index": rank}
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
        from app.domains.curriculum.services.content_order import pool_ranks

        # Same order the export writes, normalised with the same tie rule as the pool side,
        # so a legacy tie in the DB and the pool it was pushed to hash identically.
        lessons = db.query(ContentItem).filter(
            ContentItem.framework_id == fw.id, ContentItem.deleted_at.is_(None)
        ).order_by(ContentItem.order_index, ContentItem.slug).all()
        ranks = pool_ranks([{"order_index": l.order_index} for l in lessons])
        for l, rank in zip(lessons, ranks):
            ld, secs, exs = serialize_db_lesson(db, l)
            ld = {**ld, "order_index": rank}
            out[(fw.slug, l.slug)] = canonical_lesson_hash(ld, secs, exs)
    return out


# Backend decides the action + selectability for every state so no client re-derives them
# (Developer Contract invariant 2). pool_ahead -> pull to DB; db_ahead -> push to pool;
# diverged -> both sides changed, needs a human direction, so not bulk-selectable in v1.
#
# `unmanaged` = the pool has no manifest for this scope at all, i.e. it has never heard of this
# domain. Deliberately NOT folded into db_ahead: that means "the pool knows this scope and this one
# lesson is newer", and collapsing the two hides the very signal this state exists to surface.
# Pushing it IS supported (`_merge_into_pool` makedirs the scope and writes a full manifest), so the
# action is honest — but `selectable: False` keeps it out of the everyday "select all changed → push"
# sweep, because first-time canonicalisation of a whole domain is a deliberate human act, not a
# byproduct of a bulk click. The apply API still accepts an explicit push of these lessons;
# selectability governs bulk UI selection only.
_STATE_POLICY = {
    "pool_ahead": {"recommended_action": "sync_to_db", "selectable": True},
    "db_ahead": {"recommended_action": "sync_to_pool", "selectable": True},
    "unmanaged": {"recommended_action": "sync_to_pool", "selectable": False},
    "diverged": {"recommended_action": "manual_review", "selectable": False},
}


def _revision(hashes: dict) -> str:
    """A cheap aggregate revision of a set of per-lesson hashes (order-independent)."""
    blob = "".join(h for _k, h in sorted(hashes.items()))
    return hashlib.sha256(blob.encode()).hexdigest()[:12] if hashes else "empty"


def _scope_is_managed(pool_dir: str, tech: str, dom: str) -> bool:
    """Does the POOL claim this scope? Keyed on manifest.json — the pool's own declaration, and the
    same signal `list_pool_scopes` and `_pool_hashes` already use.

    Deliberately NOT "is the pool hash dict empty": that is also true for a scope whose manifest
    exists but whose lessons.json is empty or unreadable — a BROKEN pool scope, which must keep
    reading as `db_ahead` ("the pool knows this domain, its content is missing"), never as "never
    canonicalised"."""
    return os.path.isfile(os.path.join(pool_dir, tech, dom, "manifest.json"))


def diff_scope(db, tech: str, dom: str, pool_dir: str | None = None) -> dict:
    """Directional diff for one `tech/domain`. States per lesson:
    in_sync (both, equal) · pool_ahead (pool only) · db_ahead (DB only, pool manages the scope) ·
    unmanaged (DB only, pool has no manifest for the scope at all) · diverged (both, differ — v1 has
    no baseline, so the human picks the direction; v2 resolves via a synced_hash)."""
    pool_dir = pool_dir or default_pool_dir()
    pool = _pool_hashes(pool_dir, tech, dom)
    dbh = _db_hashes(db, tech, dom)
    # Computed ONCE per scope: unmanaged-ness is a property of the scope, not of each lesson, and
    # deriving it per lesson invites the two from drifting.
    managed = _scope_is_managed(pool_dir, tech, dom)
    counts = {"in_sync": 0, "pool_ahead": 0, "db_ahead": 0, "unmanaged": 0, "diverged": 0}
    artifacts = []
    for key in sorted(set(pool) | set(dbh)):
        p, d = pool.get(key), dbh.get(key)
        if p and d:
            state = "in_sync" if p == d else "diverged"
        elif p:
            state = "pool_ahead"
        else:
            state = "db_ahead" if managed else "unmanaged"
        counts[state] += 1
        if state != "in_sync":
            artifacts.append({"kind": "lesson", "path": key[0], "slug": key[1], "state": state,
                              **_STATE_POLICY[state]})
    return {
        "scope": f"{tech}/{dom}",
        "managed": managed,
        "summary": counts,
        "pool_revision": _revision(pool),
        "db_revision": _revision(dbh),
        "artifacts": artifacts,
    }


def status(db, pool_dir: str | None = None) -> dict:
    """Overall sync status across every scope in the pool OR the DB — the badge source.

    Enumerates the UNION (F1): a DB-only scope used to be omitted entirely rather than reported."""
    pool_dir = pool_dir or default_pool_dir()
    total = {"in_sync": 0, "pool_ahead": 0, "db_ahead": 0, "unmanaged": 0, "diverged": 0}
    scopes = []
    for tech, dom in list_all_scopes(db, pool_dir):
        d = diff_scope(db, tech, dom, pool_dir)
        for k in total:
            total[k] += d["summary"][k]
        # `managed` is carried explicitly rather than left inferable from `summary.unmanaged > 0`:
        # a pool-managed scope that is currently empty on the DB side has a zero count too, and the
        # UI must not read that as "unmanaged".
        scopes.append({"scope": d["scope"], "managed": d["managed"], "summary": d["summary"]})
    # `unmanaged` counts toward "not synced": a badge reading "synced" while lessons sit outside the
    # canonical pool is false, whatever the pool-known scopes say.
    synced = all(total[k] == 0 for k in ("pool_ahead", "db_ahead", "unmanaged", "diverged"))
    return {
        "synced": synced,
        "counts": total,
        "last_sync_at": None,   # Slice 3B: sourced from the sync_runs history table
        "scopes": scopes,
    }


# ---- Slice 3A: Apply (selected only) + mandatory inline Verify (ADR 0016, Contract §8/§9) ----

def _parse_selected(selected) -> set:
    """Accept [{"path","slug"}] or ["path/slug"] and return {(path_slug, lesson_slug)}."""
    out = set()
    for s in selected or []:
        if isinstance(s, dict) and s.get("path") and s.get("slug"):
            out.add((s["path"], s["slug"]))
        elif isinstance(s, str) and "/" in s:
            p, ls = s.split("/", 1)
            out.add((p, ls))
    return out


def verify_scope(db, tech: str, dom: str, keys: set, pool_dir: str) -> dict:
    """Re-diff after an apply; every applied lesson must now be `in_sync` (Contract §8). The re-diff
    recomputes both hashes, so it is the counts+hashes+re-diff check in one. Returns reusable
    verification metadata (also stored in Sync History)."""
    d = diff_scope(db, tech, dom, pool_dir)
    unresolved = {(a["path"], a["slug"]) for a in d["artifacts"]}
    remaining = sorted(f"{p}/{ls}" for (p, ls) in keys if (p, ls) in unresolved)
    return {"verified": not remaining, "selected": len(keys),
            "artifacts_verified": len(keys) - len(remaining),
            "remaining_changes": len(remaining), "remaining": remaining}


def apply_pull(db, scope: str, selected, *, status: str = "draft", pool_dir: str | None = None) -> dict:
    """Sync Pool → DB for the SELECTED lessons only, then verify. Allowed in any environment."""
    from app.scripts.import_content_pool import import_content_pool
    pool_dir = pool_dir or default_pool_dir()
    tech, dom = scope.split("/", 1)
    keys = _parse_selected(selected)
    from_rev = _revision(_db_hashes(db, tech, dom))
    t0 = time.monotonic()
    import_content_pool(db, os.path.join(pool_dir, tech, dom), status=status, only_lessons=keys)
    verification = verify_scope(db, tech, dom, keys, pool_dir)
    verification["duration_ms"] = round((time.monotonic() - t0) * 1000)
    return {"direction": "pull", "scope": scope, "applied": len(keys),
            "from_revision": from_rev, "to_revision": _revision(_db_hashes(db, tech, dom)),
            "verification": verification, "ok": verification["verified"]}


def scope_and_key_for_lesson(db, lesson_id) -> tuple[str, str] | None:
    """Resolve (`tech-slug/domain-slug`, `path-slug/lesson-slug`) for ONE lesson — the publish-
    time auto-sync hook (admin.py's `publish_content`/`publish_lesson_draft`) uses this so a
    publish route never has to know the tech/domain/framework chain itself, and can scope its
    push to exactly the lesson that was just published.

    Returns None (never raises) for anything unresolvable — a missing/soft-deleted lesson,
    framework, domain, or technology — so the caller treats "can't resolve" as "skip the sync"
    rather than an error. A publish that already committed must never be undone by a sync-side
    problem, and an unresolvable scope is exactly that class of problem.
    """
    from uuid import UUID as _UUID
    try:
        lid = _UUID(str(lesson_id))
    except (ValueError, TypeError):
        return None
    lesson = (
        db.query(ContentItem)
        .filter(ContentItem.id == lid, ContentItem.deleted_at.is_(None))
        .first()
    )
    if lesson is None or lesson.framework_id is None:
        return None
    fw = (
        db.query(Framework)
        .filter(Framework.id == lesson.framework_id, Framework.deleted_at.is_(None))
        .first()
    )
    if fw is None:
        return None
    dom = (
        db.query(Domain)
        .filter(Domain.id == fw.domain_id, Domain.deleted_at.is_(None))
        .first()
    )
    if dom is None:
        return None
    tech = (
        db.query(Technology)
        .filter(Technology.id == dom.technology_id, Technology.deleted_at.is_(None))
        .first()
    )
    if tech is None:
        return None
    return f"{tech.slug}/{dom.slug}", f"{fw.slug}/{lesson.slug}"


def apply_push(db, scope: str, selected, *, pool_dir: str | None = None) -> dict:
    """Sync DB → Pool (local canonical files) for the SELECTED lessons only, then verify. AUTHORING
    ONLY — the endpoint gates on CONTENT_AUTHORING_ENV (Contract §9). Writes files; never runs git."""
    pool_dir = pool_dir or default_pool_dir()
    tech, dom = scope.split("/", 1)
    keys = _parse_selected(selected)
    from_rev = _revision(_pool_hashes(pool_dir, tech, dom))
    t0 = time.monotonic()
    files = _merge_into_pool(db, tech, dom, keys, pool_dir)
    verification = verify_scope(db, tech, dom, keys, pool_dir)
    verification["duration_ms"] = round((time.monotonic() - t0) * 1000)
    return {"direction": "push", "scope": scope, "files_changed": files,
            "from_revision": from_rev, "to_revision": _revision(_pool_hashes(pool_dir, tech, dom)),
            "verification": verification, "ok": verification["verified"]}


def _nest_v1_by_path(lessons: dict, sections: dict, exercises: dict) -> tuple[dict, dict]:
    """v1 keys sections and exercises by lesson slug alone; v2 nests them under the path slug
    from lessons.json (lesson slugs can repeat across paths). Returns the v2 maps. A v1 key
    that no lesson in lessons.json uses is unreachable for every reader, so it is not kept."""
    nested_secs: dict = {}
    nested_exs: dict = {}
    for path_slug, lst in lessons.items():
        for lj in lst:
            ls = lj["slug"]
            if ls in sections:
                nested_secs.setdefault(path_slug, {})[ls] = sections[ls]
            if ls in exercises:
                nested_exs.setdefault(path_slug, {})[ls] = exercises[ls]
    return nested_secs, nested_exs


def _merge_into_pool(db, tech: str, dom: str, keys: set, pool_dir: str) -> list:
    """Update ONLY the selected lessons in the scope's pool JSON (v2), from the DB serialization,
    leaving every other lesson untouched. Recomputes counts. Returns the filenames written."""
    base = os.path.join(pool_dir, tech, dom)
    os.makedirs(base, exist_ok=True)

    def load(name, default):
        p = os.path.join(base, name)
        return json.load(open(p, encoding="utf-8")) if os.path.isfile(p) else default

    manifest = load("manifest.json", {"schema_version": 2})
    paths_doc = load("learning-paths.json", {"paths": []})
    lessons = load("lessons.json", {})
    sections = load("sections.json", {})
    exercises = load("exercises.json", {})
    if manifest.get("schema_version", 1) < 2:
        # This merge writes v2 and stamps the manifest v2, so a v1 scope is upgraded first.
        # Merging v2 entries into v1's flat maps produced a file no reader could parse.
        sections, exercises = _nest_v1_by_path(lessons, sections, exercises)

    t = db.query(Technology).filter(Technology.slug == tech, Technology.deleted_at.is_(None)).first()
    d = db.query(Domain).filter(
        Domain.slug == dom, Domain.technology_id == t.id, Domain.deleted_at.is_(None)).first()
    known_paths = {p["slug"] for p in paths_doc["paths"]}

    for (path_slug, lesson_slug) in keys:
        fw = db.query(Framework).filter(Framework.domain_id == d.id, Framework.slug == path_slug).first()
        lesson = db.query(ContentItem).filter(
            ContentItem.framework_id == fw.id, ContentItem.slug == lesson_slug).first()
        ld, secs, exs = serialize_db_lesson(db, lesson)
        if path_slug not in known_paths:
            paths_doc["paths"].append({
                "slug": fw.slug, "name": fw.name, "description": fw.description or "",
                "learning_outcome": fw.learning_outcome or "",
                "learning_level": getattr(fw.learning_level, "value", fw.learning_level),
                "difficulty": fw.difficulty, "path_type": fw.path_type,
                "estimated_duration": fw.estimated_duration, "order_index": fw.order_index,
                "display_order": fw.display_order, "icon": fw.icon})
            known_paths.add(path_slug)
        merged = [x for x in lessons.get(path_slug, []) if x["slug"] != lesson_slug]
        merged.append(ld)
        lessons[path_slug] = sorted(merged, key=lambda x: (x.get("order_index") or 0, x.get("slug") or ""))  # same order as _db_hashes (D6)
        sections.setdefault(path_slug, {})[lesson_slug] = secs
        exercises.setdefault(path_slug, {})[lesson_slug] = exs

    manifest.update({
        "schema_version": 2,
        "technology": {"slug": t.slug, "name": t.name, "description": t.description or "", "icon": t.icon},
        "domain": {"slug": d.slug, "name": d.name, "kind": getattr(d.kind, "value", d.kind),
                   "description": d.description or ""},
    })
    manifest["counts"] = {
        "paths": len(paths_doc["paths"]),
        "lessons": sum(len(v) for v in lessons.values()),
        "sections": sum(len(v) for path in sections.values() for v in path.values()),
        "exercises": sum(len(v) for path in exercises.values() for v in path.values()),
    }
    out = {"manifest.json": manifest, "learning-paths.json": paths_doc, "lessons.json": lessons,
           "sections.json": sections, "exercises.json": exercises}
    for name, data in out.items():
        with open(os.path.join(base, name), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
    # fix-first-learner-onboarding 2.1: a pushed lesson's tags must resolve on a fresh instance.
    used = {slug for path_slug, lesson_slug in keys
            for ld in lessons.get(path_slug, []) if ld["slug"] == lesson_slug
            for slug in ld.get("skills") or []}
    used |= {e["skill"] for path_slug, lesson_slug in keys
             for e in exercises.get(path_slug, {}).get(lesson_slug, []) if e.get("skill")}
    if used:
        from app.domains.curriculum.services.pool_skills import write_skills_file
        write_skills_file(db, os.path.join(pool_dir, tech), used)
    return list(out.keys())


# ---- Slice 3B: capabilities + Sync History (observational; Contract §10) ----

def capabilities() -> dict:
    """What this environment may do (Contract §9). The UI reads this instead of assuming the env."""
    from app.core.config import settings
    authoring = bool(settings.CONTENT_AUTHORING_ENV)
    return {"can_pull": True, "can_push": authoring,
            "environment": "authoring" if authoring else "production"}


def record_sync_run(db, *, actor_id, result: dict, selected, started_at, finished_at) -> None:
    """Write ONE Sync History row from an apply result. The CALLER wraps this in try/except:
    a history-write failure never fails a verified sync (Contract §10). Records enough to DESCRIBE
    a rollback (direction, scope, from/to revision, verification) — not to perform one."""
    from app.domains.curriculum.models.content import SyncRun
    v = result.get("verification") or {}
    db.add(SyncRun(
        actor_id=actor_id, direction=result["direction"], scope=result["scope"],
        result="success" if result.get("ok") else "failed",
        selected_count=v.get("selected") or 0,
        verified_count=v.get("artifacts_verified") or 0,
        remaining_count=v.get("remaining_changes") or 0,
        duration_ms=v.get("duration_ms"),
        from_revision=result.get("from_revision"), to_revision=result.get("to_revision"),
        verification=v, artifacts=[str(s) for s in (selected or [])],
        started_at=started_at, finished_at=finished_at,
    ))
    db.commit()


def list_sync_runs(db, limit: int = 50) -> list:
    """Recent sync runs, newest first — the Sync History panel source."""
    from app.domains.curriculum.models.content import SyncRun
    rows = db.query(SyncRun).order_by(SyncRun.created_at.desc()).limit(limit).all()
    return [{
        "id": str(r.id), "direction": r.direction, "scope": r.scope, "result": r.result,
        "selected": r.selected_count, "verified": r.verified_count, "remaining": r.remaining_count,
        "duration_ms": r.duration_ms, "from_revision": r.from_revision, "to_revision": r.to_revision,
        "started_at": r.started_at.isoformat() if r.started_at else None,
        "finished_at": r.finished_at.isoformat() if r.finished_at else None,
        "actor_id": str(r.actor_id) if r.actor_id else None,
    } for r in rows]


def utcnow():
    return datetime.now(timezone.utc)
