# Praxis924 — a curriculum plan builds around the paths a technology already has.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Found on a live console: closing the "AWS Bedrock Fundamentals" gap created an `AWS`
technology with one path in its default "Core" domain. Planning AWS afterwards proposed a
second Bedrock path, apply created it beside the real one, and the published lesson stayed
stranded in "Core". These tests pin the fix: existing paths are placed, moved, never
duplicated or lost, and a technology in that state is flagged for planning."""
import uuid

from app.domains.curriculum.models.content import ContentStatus, CurriculumPlanRun, Domain, Framework
from app.domains.curriculum.services import plan_existing_paths as pep
from app.integrations.ai import llm_service as llm_module
from app.tests.test_content_coverage_demand import _admin_headers, _sfx, _tech_with_paths


def _path(name, **kw):
    return {"name": name, "learning_level": "Foundation", **kw}


EXISTING = [{"id": "fw-1", "name": "AWS Bedrock", "domain": "Core",
             "learning_level": "Foundation", "lesson_count": 1}]


# ------------------------------ reconcile (pure) ------------------------------

def test_a_proposed_path_with_an_existing_name_is_that_path():
    planned = [{"name": "AI & ML Services", "paths": [_path("aws bedrock"), _path("SageMaker")]}]
    pep.reconcile(planned, EXISTING, technology="AWS")
    bedrock = planned[0]["paths"][0]
    assert bedrock["existing_id"] == "fw-1" and bedrock["name"] == "AWS Bedrock"
    assert bedrock["current_domain"] == "Core" and bedrock["lesson_count"] == 1
    assert "existing_id" not in planned[0]["paths"][1]


def test_an_existing_path_proposed_twice_is_listed_once():
    planned = [{"name": "AI", "paths": [_path("AWS Bedrock")]},
               {"name": "GenAI", "paths": [_path("AWS Bedrock")]}]
    pep.reconcile(planned, EXISTING, technology="AWS")
    assert sum(len(d["paths"]) for d in planned) == 1


def test_an_overlapping_new_path_is_flagged_not_merged():
    planned = [{"name": "AI", "paths": [_path("Amazon Bedrock Fundamentals"), _path("Lambda")]}]
    pep.reconcile(planned, EXISTING, technology="AWS")
    flagged, other = planned[0]["paths"]
    assert "AWS Bedrock" in (flagged.get("review_flag") or "")
    assert "existing_id" not in flagged
    assert not other.get("review_flag")


def test_an_existing_path_the_planner_forgot_is_put_back():
    planned = [{"name": "Compute", "paths": [_path("Lambda")]}]
    pep.reconcile(planned, EXISTING, technology="AWS")
    restored = [p for d in planned for p in d["paths"] if p.get("existing_id") == "fw-1"]
    assert len(restored) == 1 and restored[0]["review_flag"]
    assert any(d["name"] == "Core" and d["existing"] for d in planned)


# ------------------------------ API: plan + apply ------------------------------

def _aws(db):
    s = _sfx()
    tech, lessons = _tech_with_paths(db, f"AWS{s}", {
        "AWS Bedrock": [("Bedrock basics", ContentStatus.published)],
    })
    core = db.query(Domain).filter(Domain.technology_id == tech.id).one()
    core.slug = "core"          # the default compat domain, as get_or_create_default_domain makes it
    db.commit()
    return tech, lessons


def test_plan_tells_the_planner_about_existing_paths_and_marks_them(db_session, client, monkeypatch):
    tech, _ = _aws(db_session)
    seen = {}

    def fake_plan(**kw):
        seen.update(kw)
        return [{"name": "AI & ML Services", "kind": "specialization", "existing": False,
                 "display_order": 1, "paths": [_path("AWS Bedrock"), _path("Amazon SageMaker")]}]

    monkeypatch.setattr(llm_module.llm_service, "plan_curriculum", fake_plan)
    body = client.post(f"/api/v1/admin/technologies/{tech.id}/plan-curriculum",
                       headers=_admin_headers(db_session, client), json={"intent": "AWS for AI engineers"})

    assert body.status_code == 200, body.text
    core = next(d for d in seen["existing_domains"] if d["name"] == "Core")
    assert [p["name"] for p in core["paths"]] == ["AWS Bedrock"]
    paths = body.json()["domains"][0]["paths"]
    assert paths[0]["existing_id"] and paths[0]["current_domain"] == "Core"
    assert body.json()["existing_paths"] == [{"name": "AWS Bedrock", "domain": "Core", "lesson_count": 1}]


def test_apply_moves_the_existing_path_and_removes_the_empty_core(db_session, client):
    tech, lessons = _aws(db_session)
    fw = db_session.query(Framework).filter(Framework.name == "AWS Bedrock",
                                            Framework.id == lessons[0].framework_id).one()
    headers = _admin_headers(db_session, client)

    res = client.post(f"/api/v1/admin/technologies/{tech.id}/apply-curriculum-plan", headers=headers, json={
        "domains": [{"name": "AI & ML Services", "kind": "specialization", "paths": [
            {"name": "AWS Bedrock", "existing_id": str(fw.id), "learning_level": "Foundation"},
            {"name": "Amazon SageMaker", "learning_level": "Intermediate"},
        ]}],
    })

    assert res.status_code == 200, res.text
    out = res.json()
    assert (out["paths_moved"], out["paths_created"], out["domains_removed"]) == (1, 1, 1)
    db_session.expire_all()
    moved = db_session.get(Framework, fw.id)
    assert moved.domain.name == "AI & ML Services"
    assert moved.id == lessons[0].framework_id               # same path: lessons rode along
    names = [f.name for f in db_session.query(Framework).join(Domain)
             .filter(Domain.technology_id == tech.id, Framework.deleted_at.is_(None))]
    assert sorted(names) == ["AWS Bedrock", "Amazon SageMaker"]   # no twin
    assert not db_session.query(Domain).filter(Domain.technology_id == tech.id, Domain.slug == "core",
                                               Domain.deleted_at.is_(None)).count()


def test_apply_never_creates_a_twin_of_an_existing_path_by_name(db_session, client):
    """Even without `existing_id` (a hand-built plan), the same name means the same path."""
    tech, lessons = _aws(db_session)
    res = client.post(f"/api/v1/admin/technologies/{tech.id}/apply-curriculum-plan",
                      headers=_admin_headers(db_session, client), json={
        "domains": [{"name": "Generative AI", "paths": [{"name": "aws bedrock"}]}],
    })
    assert res.status_code == 200, res.text
    assert (res.json()["paths_moved"], res.json()["paths_created"]) == (1, 0)


def test_apply_rejects_an_existing_id_from_another_technology(db_session, client):
    tech, _ = _aws(db_session)
    res = client.post(f"/api/v1/admin/technologies/{tech.id}/apply-curriculum-plan",
                      headers=_admin_headers(db_session, client), json={
        "domains": [{"name": "X", "paths": [{"name": "Bogus", "existing_id": str(uuid.uuid4())}]}],
    })
    assert res.status_code == 200 and res.json()["skipped"]


# ------------------------------ needs_roadmap ------------------------------

def test_needs_roadmap_flags_a_technology_with_no_structure(db_session, client):
    lone, _ = _aws(db_session)
    s = _sfx()
    structured, _ = _tech_with_paths(db_session, f"Struct{s}", {"A": [], "B": []})   # domain slug not "core"

    flags = pep.needs_roadmap(db_session, [lone.id, structured.id])
    assert flags == {lone.id: True, structured.id: False}

    listed = client.get("/api/v1/admin/technologies", headers=_admin_headers(db_session, client)).json()
    assert next(t for t in listed if t["id"] == str(lone.id))["needs_roadmap"] is True

    db_session.add(CurriculumPlanRun(technology_id=lone.id, planner_version="1", proposal=[], status="approved"))
    db_session.commit()
    assert pep.needs_roadmap(db_session, [lone.id]) == {lone.id: False}


def test_draft_into_a_new_technology_says_it_needs_a_roadmap(db_session, client):
    from app.domains.learning.repositories.skill_repository import skill_repository

    s = _sfx()
    skill = skill_repository.upsert_canonical_skill(db_session, slug=f"heron{s}", name=f"Heron{s}", description="x")
    db_session.commit()
    res = client.post(f"/api/v1/admin/skills/{skill.id}/draft-lesson", headers=_admin_headers(db_session, client),
                      json={"new_technology_name": f"Heron{s}", "new_path_name": "Foundations"})
    assert res.status_code == 201, res.text
    assert res.json()["needs_roadmap"] is True and res.json()["technology"] == f"Heron{s}"
