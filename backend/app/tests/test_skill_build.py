# Praxis924 — build a skill's lessons from Content Gaps: plan (writes nothing), then apply.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
import uuid

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Framework, GenerationStatus, Technology
from app.domains.learning.models.skill import ContentItemSkill
from app.domains.learning.repositories.skill_repository import skill_repository
from app.integrations.ai import llm_service as llm_module
from app.tests.test_content_coverage_demand import _admin_headers, _sfx, _tech_with_paths

PLAN = [
    {"title": "What Bedrock is for", "topic": "Bedrock", "level": "basic", "objective": "Explain it"},
    {"title": "Invoking models", "topic": "InvokeModel", "level": "basic", "objective": "Call a model"},
    {"title": "Knowledge bases", "topic": "RAG", "level": "intermediate", "objective": "Ground answers"},
]


def _skill(db, name):
    skill = skill_repository.upsert_canonical_skill(db, slug=f"s-{_sfx()}", name=name, description="Build on AWS Bedrock")
    db.commit()
    return skill


def _fake_planner(monkeypatch, lessons=PLAN):
    seen = {}

    def fake(**kw):
        seen.update(kw)
        return [dict(l) for l in lessons]

    monkeypatch.setattr(llm_module.llm_service, "plan_lessons", fake)
    return seen


def test_plan_creates_nothing_even_for_a_new_technology(db_session, client, monkeypatch):
    s = _sfx()
    skill = _skill(db_session, f"Bedrock {s}")
    seen = _fake_planner(monkeypatch)
    before = db_session.query(Technology).count(), db_session.query(Framework).count()

    res = client.post(f"/api/v1/admin/skills/{skill.id}/plan-build", headers=_admin_headers(db_session, client),
                      json={"new_technology_name": f"Cloud{s}", "new_path_name": "Bedrock"})

    assert res.status_code == 200, res.text
    body = res.json()
    assert body["new_technology"] and body["new_path"] and len(body["lessons"]) == 3
    assert (db_session.query(Technology).count(), db_session.query(Framework).count()) == before
    # The planner is told which competency the lessons serve.
    assert f"Bedrock {s}" in seen["notes"] and seen["path"] == "Bedrock"


def test_plan_in_an_existing_path_knows_its_lessons_and_siblings(db_session, client, monkeypatch):
    s = _sfx()
    tech, lessons = _tech_with_paths(db_session, f"T{s}", {
        "Bedrock": [("Invoking models", ContentStatus.published)],
        "Lambda": [],
    })
    skill = _skill(db_session, f"Bedrock {s}")
    seen = _fake_planner(monkeypatch)

    res = client.post(f"/api/v1/admin/skills/{skill.id}/plan-build", headers=_admin_headers(db_session, client),
                      json={"framework_id": str(lessons[0].framework_id)})

    body = res.json()
    assert res.status_code == 200 and not body["new_path"]
    assert body["existing_lessons"] == ["Invoking models"]
    assert "Invoking models" in seen["notes"] and seen["siblings"] == ["Lambda"]
    dup = next(l for l in body["lessons"] if l["title"] == "Invoking models")
    assert "already has" in dup["review_flag"]


def test_apply_creates_tagged_pending_drafts_in_a_new_technology(db_session, client):
    s = _sfx()
    skill = _skill(db_session, f"Bedrock {s}")
    res = client.post(f"/api/v1/admin/skills/{skill.id}/apply-build", headers=_admin_headers(db_session, client),
                      json={"new_technology_name": f"Cloud{s}", "new_path_name": "Bedrock", "lessons": PLAN[:2]})

    assert res.status_code == 200, res.text
    body = res.json()
    assert body["technology"] == f"Cloud{s}" and body["path"] == "Bedrock" and body["needs_roadmap"] is True
    ids = [uuid.UUID(i) for i in body["lesson_ids"]]
    items = db_session.query(ContentItem).filter(ContentItem.id.in_(ids)).order_by(ContentItem.order_index).all()
    assert [i.title for i in items] == ["What Bedrock is for", "Invoking models"]
    assert all(i.status == ContentStatus.draft and i.generation_status == GenerationStatus.pending for i in items)
    tagged = {r.content_item_id for r in db_session.query(ContentItemSkill).filter(ContentItemSkill.skill_id == skill.id)}
    assert set(ids) <= tagged

    content = client.get(f"/api/v1/admin/skills/{skill.id}/content", headers=_admin_headers(db_session, client)).json()
    assert content["recommended_action"] == "publish_draft"
    assert all(d["generation_status"] == "pending" for d in content["drafts"])


def test_apply_skips_titles_the_path_already_has(db_session, client):
    s = _sfx()
    tech, lessons = _tech_with_paths(db_session, f"T{s}", {"Bedrock": [("Invoking models", ContentStatus.published)]})
    skill = _skill(db_session, f"Bedrock {s}")
    res = client.post(f"/api/v1/admin/skills/{skill.id}/apply-build", headers=_admin_headers(db_session, client),
                      json={"framework_id": str(lessons[0].framework_id), "lessons": PLAN})
    body = res.json()
    assert len(body["lesson_ids"]) == 2 and len(body["skipped"]) == 1


def test_apply_needs_at_least_one_lesson(db_session, client):
    skill = _skill(db_session, f"Empty {_sfx()}")
    res = client.post(f"/api/v1/admin/skills/{skill.id}/apply-build", headers=_admin_headers(db_session, client),
                      json={"new_technology_name": "X", "new_path_name": "Y", "lessons": []})
    assert res.status_code == 422
