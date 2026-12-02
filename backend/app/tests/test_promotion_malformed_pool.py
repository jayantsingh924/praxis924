# Praxis924 — harden-forward-content-promotion, §4/§5: malformed pool content fails cleanly,
# and a failed import commits nothing.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import json
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.domains.curriculum.models.content import ContentItem
from app.scripts import ci_content_gate
from app.scripts.import_content_pool import PoolFormatError, import_content_pool

TECH, DOM, PATH = "t-malformed", "d-malformed", "p1"


def _write_manifest(base, technology=None, domain=None, schema_version=2):
    os.makedirs(base, exist_ok=True)
    manifest = {"schema_version": schema_version, "counts": {}}
    if technology is not None:
        manifest["technology"] = technology
    if domain is not None:
        manifest["domain"] = domain
    with open(os.path.join(base, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f)


def _write(base, name, data):
    with open(os.path.join(base, name), "w", encoding="utf-8") as f:
        json.dump(data, f)


def _good_pool(base):
    _write_manifest(base, technology={"slug": TECH, "name": "T"},
                    domain={"slug": DOM, "name": "D", "kind": "core"})
    _write(base, "learning-paths.json", {"paths": [{"slug": PATH, "name": "P1"}]})
    _write(base, "lessons.json", {PATH: [
        {"slug": "l1", "title": "L1", "topic": "t", "level": "basic", "order_index": 0,
         "objective": "o", "exclusions": []},
    ]})
    _write(base, "sections.json", {PATH: {"l1": []}})
    _write(base, "exercises.json", {PATH: {"l1": []}})


# ── 4: clean, coded errors instead of raw crashes ───────────────────────────────────────────

def test_invalid_json_in_lessons_file_is_rejected_with_a_clear_message(db_session, tmp_path):
    base = os.path.join(str(tmp_path), TECH, DOM)
    _good_pool(base)
    with open(os.path.join(base, "lessons.json"), "w", encoding="utf-8") as f:
        f.write("{ not valid json ]")

    try:
        import_content_pool(db_session, base)
        assert False, "expected PoolFormatError"
    except PoolFormatError as exc:
        assert "lessons.json" in str(exc)


def test_lesson_missing_slug_is_rejected_with_a_clear_message(db_session, tmp_path):
    base = os.path.join(str(tmp_path), TECH, DOM)
    _good_pool(base)
    _write(base, "lessons.json", {PATH: [
        {"title": "No slug here", "topic": "t", "level": "basic", "order_index": 0},
    ]})

    try:
        import_content_pool(db_session, base)
        assert False, "expected PoolFormatError"
    except PoolFormatError as exc:
        assert "'slug'" in str(exc)


def test_ci_gate_returns_nonzero_and_prints_the_error_on_malformed_pool(tmp_path, capsys, monkeypatch):
    """`ci_content_gate.main()` uses its own module-global `engine`/`SessionLocal` (it's designed
    to run standalone via `DATABASE_URL=...`), so it's pointed at an isolated SQLite engine here —
    same technique used throughout this repo's test suite for module-global-session code."""
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    monkeypatch.setattr(ci_content_gate, "engine", engine)
    monkeypatch.setattr(ci_content_gate, "SessionLocal", factory)

    base = os.path.join(str(tmp_path), TECH, DOM)
    _good_pool(base)
    with open(os.path.join(base, "manifest.json"), "w", encoding="utf-8") as f:
        f.write("not json at all")

    exit_code = ci_content_gate.main(str(tmp_path))
    assert exit_code == 1
    out = capsys.readouterr().out
    assert "MALFORMED POOL" in out
    assert "manifest.json" in out


def test_well_formed_pool_still_imports_successfully_unchanged(db_session, tmp_path):
    """Confirms task 4.4's requirement: the error-handling wrapping changes NOTHING for
    well-formed input."""
    base = os.path.join(str(tmp_path), TECH, DOM)
    _good_pool(base)
    counts = import_content_pool(db_session, base, status="draft")
    assert counts["lessons"] == 1
    assert db_session.query(ContentItem).filter(ContentItem.slug == "l1").first() is not None


# ── 5: a failed import commits nothing from that call ───────────────────────────────────────

def test_failed_import_commits_none_of_the_lessons_from_that_call(db_session, tmp_path):
    base = os.path.join(str(tmp_path), TECH, DOM)
    _write_manifest(base, technology={"slug": TECH, "name": "T"},
                    domain={"slug": DOM, "name": "D", "kind": "core"})
    _write(base, "learning-paths.json", {"paths": [{"slug": PATH, "name": "P1"}]})
    _write(base, "lessons.json", {PATH: [
        {"slug": "good-1", "title": "Good 1", "topic": "t", "level": "basic", "order_index": 0},
        {"slug": "good-2", "title": "Good 2", "topic": "t", "level": "basic", "order_index": 1},
        {"title": "Missing slug — this one is broken", "topic": "t", "level": "basic", "order_index": 2},
    ]})
    _write(base, "sections.json", {PATH: {"good-1": [], "good-2": []}})
    _write(base, "exercises.json", {PATH: {"good-1": [], "good-2": []}})

    try:
        import_content_pool(db_session, base)
        assert False, "expected PoolFormatError"
    except PoolFormatError:
        pass

    # `import_content_pool` never commits before raising (single `db.commit()` at the very end,
    # design D12) — but the flushed-and-not-yet-committed rows ARE visible to a query on this
    # SAME still-open session (ordinary same-transaction read-your-own-writes, nothing to do
    # with durability). The real atomicity guarantee comes from every actual caller (the CLI's
    # `finally: db.close()`, FastAPI's `get_db()` `finally: db.close()`) discarding an open
    # transaction on close — so the correct way to observe atomicity is to roll back first,
    # exactly as a real caller's teardown would, THEN check nothing survived.
    db_session.rollback()
    remaining = db_session.query(ContentItem).filter(
        ContentItem.slug.in_(["good-1", "good-2"])).all()
    assert remaining == [], (
        "a failed import must commit NOTHING from that call once the session is rolled back/"
        "closed as every real caller's teardown does — a partial commit (the first two lessons "
        "persisted, the third not) would be worse than failing outright"
    )
