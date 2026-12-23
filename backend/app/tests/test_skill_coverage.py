# Praxis924 — skill coverage is reported, gated and shown (fix-first-learner-onboarding 3.1-3.3).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Audit F2: an empty skill graph booted silently, passed CI and showed nothing to admins.

  * an untagged lesson of an onboarding track is reported (published only, except in the gate);
  * an active taxonomy skill with no lesson is reported only where its curriculum is present;
  * a `planned` skill is never reported;
  * the CI gate fails on an untagged pool lesson and names it;
  * admin Content Gaps lists untagged published lessons;
  * publishing an untagged lesson succeeds with a warning.
"""
import json
import uuid

from app.core.security import get_password_hash
from app.domains.curriculum.models.content import (
    ContentItem, ContentStatus, Domain, Framework, GenerationStatus, Technology,
)
from app.domains.identity.models.user import User, UserRole
from app.domains.learning.models.skill import ContentItemSkill, SkillNode
from app.domains.learning.services import skill_coverage
from app.domains.learning.services.skill_taxonomy import Cover, Taxonomy, TaxonomySkill

PW = "strongPassword123!"


def _sfx():
    return uuid.uuid4().hex[:6]


def _tax(*skills, eligible=("pyx",)):
    t = Taxonomy(technologies={e: True for e in eligible})
    for slug, status, paths, file in skills:
        t.skills[slug] = TaxonomySkill(
            slug=slug, name=slug.title(), description="", level="foundation", status=status,
            aliases=(), prerequisites=(), covers=tuple(Cover(path=p) for p in paths),
            ratified=None, order_index=0, source_file=f"/x/{file}")
    return t


def _world(db, tech_slug="pyx", path="basics-path", status=ContentStatus.published, tag=None):
    tech = db.query(Technology).filter_by(slug=tech_slug).first() or Technology(slug=tech_slug, name=tech_slug)
    db.add(tech)
    db.flush()
    d = Domain(technology_id=tech.id, slug=f"d-{_sfx()}", name="D", kind="core")
    db.add(d)
    db.flush()
    fw = Framework(domain_id=d.id, slug=path, name=path)
    db.add(fw)
    db.flush()
    item = ContentItem(framework_id=fw.id, slug=f"l-{_sfx()}", title="Lesson", status=status,
                       generation_status=GenerationStatus.generated, order_index=0)
    db.add(item)
    db.flush()
    if tag:
        node = db.query(SkillNode).filter_by(slug=tag, framework_id=None).first() or \
            SkillNode(framework_id=None, slug=tag, name=tag, source="admin")
        db.add(node)
        db.flush()
        db.add(ContentItemSkill(content_item_id=item.id, skill_id=node.id))
    db.commit()
    return item


def _mine(rows, item):
    return [r for r in rows if r["id"] == str(item.id)]


# ── 3.1 report ───────────────────────────────────────────────────────────────

def test_untagged_lesson_of_an_eligible_track_is_reported(db_session):
    tech = f"pyx{_sfx()}"
    item = _world(db_session, tech_slug=tech)
    r = skill_coverage.report(db_session, _tax(eligible=(tech,)))
    row = _mine(r.untagged, item)
    assert row and row[0]["technology"] == tech and row[0]["path"] == "basics-path"


def test_tagged_drafts_and_ineligible_tracks_are_not_reported(db_session):
    tech, other = f"pyx{_sfx()}", f"aws{_sfx()}"
    tagged = _world(db_session, tech_slug=tech, tag=f"s-{_sfx()}")
    draft = _world(db_session, tech_slug=tech, status=ContentStatus.draft)
    ineligible = _world(db_session, tech_slug=other)
    r = skill_coverage.report(db_session, _tax(eligible=(tech,)))
    assert not _mine(r.untagged, tagged) and not _mine(r.untagged, draft) and not _mine(r.untagged, ineligible)
    # The gate counts drafts: every pool lesson will be published.
    assert _mine(skill_coverage.report(db_session, _tax(eligible=(tech,)), published_only=False).untagged, draft)


def test_active_skill_without_lessons_is_reported_only_where_its_path_is_here(db_session):
    path = f"p-{_sfx()}"
    _world(db_session, path=path)
    tax = _tax((f"here-{path}", "active", [path], "pyx.yaml"),
               (f"away-{path}", "active", [f"absent-{path}"], "pyx.yaml"),
               (f"plan-{path}", "planned", [path], "pyx.yaml"))
    slugs = {r["slug"] for r in skill_coverage.report(db_session, tax).uncovered}
    assert f"here-{path}" in slugs
    assert f"away-{path}" not in slugs, "a pool without that curriculum must not fail for it"
    assert f"plan-{path}" not in slugs, "planned skills are honest gaps, never findings"


def test_a_skill_with_a_lesson_is_covered(db_session):
    path, slug = f"p-{_sfx()}", f"cov-{_sfx()}"
    _world(db_session, path=path, tag=slug)
    tax = _tax((slug, "active", [path], "pyx.yaml"))
    assert slug not in {r["slug"] for r in skill_coverage.report(db_session, tax).uncovered}


def test_summary_line_is_logged(db_session, caplog):
    import logging
    _world(db_session, tech_slug=f"pyx{_sfx()}")
    with caplog.at_level(logging.INFO):
        skill_coverage.log_summary(db_session)
    assert "Skill coverage" in caplog.text and "untagged=" in caplog.text


def test_startup_runs_the_summary():
    import inspect
    from app import main
    assert "log_summary(db)" in inspect.getsource(main.lifespan)


# ── 3.1 CI gate ──────────────────────────────────────────────────────────────

def _pool(tmp_path, lesson_skills):
    base = tmp_path / "python" / "starter"
    base.mkdir(parents=True)
    (base / "manifest.json").write_text(json.dumps({"schema_version": 2,
        "technology": {"slug": "python", "name": "Python"},
        "domain": {"slug": "starter", "name": "Starter", "kind": "core"}}))
    (base / "learning-paths.json").write_text(json.dumps({"paths": [{"slug": "gate-path", "name": "P"}]}))
    lesson = {"slug": "orphan-lesson", "title": "Orphan", "level": "basic", "order_index": 0}
    if lesson_skills is not None:
        lesson["skills"] = lesson_skills
    (base / "lessons.json").write_text(json.dumps({"gate-path": [lesson]}))
    (base / "sections.json").write_text(json.dumps({"gate-path": {"orphan-lesson": []}}))
    (base / "exercises.json").write_text(json.dumps({"gate-path": {"orphan-lesson": []}}))
    if lesson_skills:
        (tmp_path / "python" / "skills.json").write_text(json.dumps({"schema_version": 1,
            "skills": [{"slug": s, "name": s} for s in lesson_skills], "edges": []}))
    return str(tmp_path)


def _gate(monkeypatch, db_session, pool, capsys):
    from app.scripts import ci_content_gate
    monkeypatch.setattr(ci_content_gate, "SessionLocal", lambda: db_session)
    monkeypatch.setattr(db_session, "close", lambda: None)
    monkeypatch.setattr(ci_content_gate.Base.metadata, "create_all", lambda *a, **k: None)
    code = ci_content_gate.main(pool)
    return code, capsys.readouterr().out


def test_gate_fails_on_an_untagged_pool_lesson_and_names_it(db_session, tmp_path, monkeypatch, capsys):
    code, out = _gate(monkeypatch, db_session, _pool(tmp_path, None), capsys)
    assert code == 1
    assert "[coverage] untagged lesson python/gate-path/orphan-lesson" in out


def test_gate_coverage_passes_once_the_lesson_is_tagged(db_session, tmp_path, monkeypatch, capsys):
    _code, out = _gate(monkeypatch, db_session, _pool(tmp_path, ["python"]), capsys)
    assert "untagged lesson python/gate-path/orphan-lesson" not in out


# ── 3.3 admin ────────────────────────────────────────────────────────────────

def _admin(db_session, client):
    admin = User(email=f"adm-{_sfx()}@ex.com", password_hash=get_password_hash(PW), full_name="A", target_role="Admin",
                 role=UserRole.admin, is_active=True)
    db_session.add(admin)
    db_session.commit()
    tok = client.post("/api/v1/auth/token", json={"email": admin.email, "password": PW}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_content_gaps_lists_untagged_published_lessons(db_session, client):
    item = _world(db_session, tech_slug="python", path=f"p-{_sfx()}")
    body = client.get("/api/v1/admin/content-gaps?limit=1000", headers=_admin(db_session, client)).json()
    assert any(r["id"] == str(item.id) for r in body["untagged_lessons"])
    assert body["untagged_total"] >= 1 and "uncovered_skills" in body


def test_publishing_an_untagged_lesson_warns_but_succeeds(db_session, client):
    item = _world(db_session, tech_slug="python", path=f"p-{_sfx()}", status=ContentStatus.draft)
    h = _admin(db_session, client)
    r = client.post(f"/api/v1/admin/content/{item.id}/publish", headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "published"
    assert r.json()["warnings"] and "no skill tag" in r.json()["warnings"][0]


def test_publishing_a_tagged_lesson_has_no_warning(db_session, client):
    item = _world(db_session, tech_slug="python", path=f"p-{_sfx()}", status=ContentStatus.draft,
                  tag=f"s-{_sfx()}")
    r = client.post(f"/api/v1/admin/content/{item.id}/publish", headers=_admin(db_session, client))
    assert r.status_code == 200 and r.json()["warnings"] == []
