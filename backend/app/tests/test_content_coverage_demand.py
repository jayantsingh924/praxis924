# Praxis924 — Content coverage + the supply/demand bridge.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Admin builds the content universe once; Praxis assembles it per learner.

The rule these pin: a goal's outcome picture must show EVERY required skill, and the ones
Praxis cannot teach yet must say so — never be quietly dropped so the journey looks complete.
Each such skill records demand ONCE per (learner, goal), because a goal path is recomputed on
every read and a queue that counts page loads tells admin nothing.

The end-to-end promise is the last test: publish and tag one lesson for a missing skill, and
the gap becomes a normal learn action on the next recomputation — for every learner, with no
learner-specific course generated anywhere.
"""
import uuid
from datetime import datetime, timezone

from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.administration.models.content_demand import ContentDemandEvent
from app.domains.learning.models.learner_state import LearnerSkillState
from app.domains.learning.models.progress import ExerciseAttempt
from app.domains.learning.models.skill import SkillNode
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.learning.repositories.mastery_repository import mastery_repository
from app.domains.learning.repositories.skill_repository import skill_repository
from app.domains.curriculum.services import content_demand_service
from app.domains.learning.services.goal_path_service import goal_path_service

NOW = datetime(2026, 8, 20, tzinfo=timezone.utc)
PASSWORD = "strongPassword123!"

# Names matter: extraction matches a JD against canonical skill names.
JD = """Applied AI Engineer

You will own Retrieval Augmented Generation and RAG Evaluation end to end,
and design HTTP API Design for the serving layer.
"""


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _learner(db) -> User:
    u = User(email=f"cov-{_sfx()}@ex.com", password_hash=get_password_hash(PASSWORD),
             full_name="L", experience_level=ExperienceLevel.fresher, target_role="Dev")
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _framework(db) -> Framework:
    s = _sfx()
    t = Technology(name=f"T-{s}", slug=f"t-{s}")
    db.add(t)
    db.commit()
    d = Domain(technology_id=t.id, name="Core", slug=f"core-{s}", kind="core")
    db.add(d)
    db.commit()
    fw = Framework(domain_id=d.id, name="Serving", slug=f"serving-{s}")
    db.add(fw)
    db.commit()
    return fw


def _publish_lesson_for(db, fw, skill, title: str) -> ContentItem:
    lesson = ContentItem(framework_id=fw.id, title=title, slug=f"{title.lower().replace(' ', '-')}-{_sfx()}",
                         status=ContentStatus.published)
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    skill_repository.tag_lesson_skill(db, content_item_id=lesson.id, skill_id=skill.id)
    db.commit()
    return lesson


def _world(db):
    """Three required skills; only ONE has published content. The other two are real gaps."""
    fw = _framework(db)
    api = skill_repository.upsert_canonical_skill(
        db, slug="http-api-design", name="HTTP API Design", description="HTTP API Design")
    rag = skill_repository.upsert_canonical_skill(
        db, slug="retrieval-augmented-generation", name="Retrieval Augmented Generation",
        description="RAG")
    ragev = skill_repository.upsert_canonical_skill(
        db, slug="rag-evaluation", name="RAG Evaluation", description="RAG Evaluation")
    _publish_lesson_for(db, fw, api, "Designing Endpoints")
    return {"fw": fw, "api": api, "rag": rag, "ragev": ragev}


def _build(db, user):
    goal = goal_path_service.create_from_jd(db, user_id=user.id, jd_text=JD, title="Applied AI")
    return goal, goal_path_service.build_path(db, goal=goal, now=NOW)


def _gap_slugs(result) -> set:
    return {i["skill_slug"] for i in result["path"] if i["action"] == "content_gap"}


# --- 1 + 2. coverage ---------------------------------------------------------

def test_covered_and_uncovered_skills_are_both_reported(db_session):
    """The whole outcome, not just the part Praxis can teach."""
    w = _world(db_session)
    user = _learner(db_session)

    _goal, result = _build(db_session, user)

    s = result["summary"]
    assert s["required_skills"] == s["covered_skills"] + s["content_gaps"]
    assert s["covered_skills"] >= 1 and s["content_gaps"] >= 2
    # The covered skill is taught; the uncovered ones are NAMED, not dropped.
    assert any(i["action"] == "learn" and i["skill_slug"] == w["api"].slug for i in result["path"])
    assert {w["rag"].slug, w["ragev"].slug} <= _gap_slugs(result)


# --- 3 + 4. demand is recorded once, not per recomputation -------------------

def test_content_gap_records_demand(db_session):
    w = _world(db_session)
    user = _learner(db_session)

    goal, _ = _build(db_session, user)

    rows = db_session.query(ContentDemandEvent).filter(
        ContentDemandEvent.user_id == user.id, ContentDemandEvent.goal_id == goal.id).all()
    assert {r.skill_id for r in rows} == {w["rag"].id, w["ragev"].id}
    assert w["api"].id not in {r.skill_id for r in rows}   # covered skills are not demand


def test_recomputing_the_path_does_not_inflate_demand(db_session):
    """A goal path is rebuilt on every read. Demand that counted page loads would make the
    admin queue meaningless."""
    _w = _world(db_session)
    user = _learner(db_session)
    goal, _ = _build(db_session, user)
    first = db_session.query(ContentDemandEvent).filter(ContentDemandEvent.goal_id == goal.id).count()

    for _ in range(4):
        goal_path_service.build_path(db_session, goal=goal, now=NOW)

    assert db_session.query(ContentDemandEvent).filter(
        ContentDemandEvent.goal_id == goal.id).count() == first
    queue = {row["skill_slug"]: row["demand"] for row in content_demand_service.demand_queue(db_session)}
    assert queue.get("rag-evaluation") == 1


# --- 5 + 6. demand aggregates across learners, and follows ACTIVE goals -------

def test_each_learner_adds_demand_independently(db_session):
    _w = _world(db_session)
    a, b = _learner(db_session), _learner(db_session)
    _build(db_session, a)
    _build(db_session, b)

    queue = {row["skill_slug"]: row for row in content_demand_service.demand_queue(db_session)}
    assert queue["rag-evaluation"]["demand"] == 2
    assert queue["rag-evaluation"]["learners"] == 2


def test_archived_goals_stop_counting_as_demand(db_session):
    """No cleanup job: the count is derived from goals that are still active, so changing
    goals or redoing onboarding removes the ask immediately."""
    _w = _world(db_session)
    user = _learner(db_session)
    goal, _ = _build(db_session, user)

    goal.status = "archived"
    db_session.commit()

    queue = {row["skill_slug"] for row in content_demand_service.demand_queue(db_session)}
    assert "rag-evaluation" not in queue
    # The history is kept — it answers "what did learners need, and when?"
    assert db_session.query(ContentDemandEvent).filter(ContentDemandEvent.goal_id == goal.id).count() > 0


def test_demand_queue_is_ordered_by_demand(db_session):
    w = _world(db_session)
    a, b = _learner(db_session), _learner(db_session)
    _build(db_session, a)
    goal_b, _ = _build(db_session, b)
    # Only learner A still needs RAG Evaluation: drop B's demand for it.
    db_session.query(ContentDemandEvent).filter(
        ContentDemandEvent.goal_id == goal_b.id,
        ContentDemandEvent.skill_id == w["ragev"].id).delete(synchronize_session=False)
    db_session.commit()

    rows = content_demand_service.demand_queue(db_session)
    demands = [r["demand"] for r in rows]
    assert demands == sorted(demands, reverse=True)


# --- 7. publishing content closes the gap, for everyone ----------------------

def test_publishing_content_turns_the_gap_into_a_learn_action(db_session):
    """The reuse-first promise: admin builds the lesson ONCE, tags it, and the existing goal
    path picks it up on the next recomputation. No learner-specific course is generated."""
    w = _world(db_session)
    user = _learner(db_session)
    goal, before = _build(db_session, user)
    assert w["ragev"].slug in _gap_slugs(before)

    _publish_lesson_for(db_session, w["fw"], w["ragev"], "Evaluating RAG Systems")

    after = goal_path_service.build_path(db_session, goal=goal, now=NOW)

    assert w["ragev"].slug not in _gap_slugs(after)
    assert any(i["action"] == "learn" and i["skill_slug"] == w["ragev"].slug for i in after["path"])
    assert after["summary"]["covered_skills"] == before["summary"]["covered_skills"] + 1
    assert after["summary"]["content_gaps"] == before["summary"]["content_gaps"] - 1


# --- 8 + 9 + 10. nothing else moves ------------------------------------------

def test_learner_evidence_is_untouched_by_demand_recording(db_session):
    w = _world(db_session)
    user = _learner(db_session)
    mastery_repository.apply_attempt_evidence(
        db_session, user_id=user.id, skill_id=w["api"].id, correct=True, at=NOW,
        is_first_attempt_on_item=True)
    db_session.commit()

    _build(db_session, user)

    assert db_session.query(LearnerSkillState).filter(
        LearnerSkillState.user_id == user.id).count() == 1
    assert db_session.query(ExerciseAttempt).filter(ExerciseAttempt.user_id == user.id).count() == 0


def test_path_ordering_and_dedupe_survive_coverage(db_session):
    w = _world(db_session)
    # One lesson evidencing TWO required skills — the dedupe case.
    extra = _publish_lesson_for(db_session, w["fw"], w["rag"], "RAG Basics")
    skill_repository.tag_lesson_skill(db_session, content_item_id=extra.id, skill_id=w["api"].id)
    db_session.commit()
    user = _learner(db_session)

    _goal, result = _build(db_session, user)

    lesson_ids = [i["lesson_id"] for i in result["path"] if i["action"] == "learn"]
    assert len(lesson_ids) == len(set(lesson_ids))
    assert result["summary"]["action_count"] == len(result["path"])


def test_admin_endpoint_lists_the_queue(db_session, client):
    _w = _world(db_session)
    learner = _learner(db_session)
    _build(db_session, learner)
    admin = User(email=f"adm-{_sfx()}@ex.com", password_hash=get_password_hash(PASSWORD),
                 full_name="A", experience_level=ExperienceLevel.fresher, target_role="Dev",
                 role=UserRole.admin, is_active=True)
    db_session.add(admin)
    db_session.commit()
    tok = client.post("/api/v1/auth/token",
                      json={"email": admin.email, "password": PASSWORD}).json()["access_token"]

    resp = client.get("/api/v1/admin/content-gaps", headers={"Authorization": f"Bearer {tok}"})

    assert resp.status_code == 200
    slugs = {i["skill_slug"] for i in resp.json()["items"]}
    assert "rag-evaluation" in slugs


def test_learner_without_a_goal_records_no_demand(db_session):
    """Legacy learners keep working and generate no phantom demand."""
    _w = _world(db_session)
    user = _learner(db_session)

    assert db_session.query(ContentDemandEvent).filter(
        ContentDemandEvent.user_id == user.id).count() == 0


def test_publishing_content_removes_the_skill_from_the_admin_queue(db_session):
    """A skill leaves the queue by getting CONTENT, never by being marked resolved. The demand
    rows stay as history — but admin must not keep seeing work they already did."""
    w = _world(db_session)
    user = _learner(db_session)
    _build(db_session, user)
    assert "rag-evaluation" in {r["skill_slug"] for r in content_demand_service.demand_queue(db_session)}

    _publish_lesson_for(db_session, w["fw"], w["ragev"], "Evaluating RAG Systems")

    assert "rag-evaluation" not in {r["skill_slug"] for r in content_demand_service.demand_queue(db_session)}
    # History is intact: what learners needed, and when, is still answerable.
    assert db_session.query(ContentDemandEvent).filter(
        ContentDemandEvent.skill_id == w["ragev"].id).count() > 0


# --- the step BEFORE a content gap: no canonical skill at all -----------------

def _admin(db) -> User:
    a = User(email=f"adm-{_sfx()}@ex.com", password_hash=get_password_hash(PASSWORD),
             full_name="A", experience_level=ExperienceLevel.fresher, target_role="Dev",
             role=UserRole.admin, is_active=True)
    db.add(a)
    db.commit()
    return a


def _admin_headers(db, client) -> dict:
    a = _admin(db)
    tok = client.post("/api/v1/auth/token",
                      json={"email": a.email, "password": PASSWORD}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_creating_a_skill_twice_does_not_split_the_competency(db_session, client):
    """Two nodes for one competency silently split mastery, so the create is idempotent."""
    headers = _admin_headers(db_session, client)
    first = client.post("/api/v1/admin/skills", headers=headers,
                        json={"slug": "rag-evaluation", "name": "RAG Evaluation"})
    second = client.post("/api/v1/admin/skills", headers=headers,
                         json={"slug": "rag-evaluation", "name": "RAG Evaluation (v2)"})

    assert first.json()["id"] == second.json()["id"]


def test_skill_creation_requires_admin(db_session, client):
    user = _learner(db_session)
    tok = client.post("/api/v1/auth/token",
                      json={"email": user.email, "password": PASSWORD}).json()["access_token"]
    resp = client.post("/api/v1/admin/skills", headers={"Authorization": f"Bearer {tok}"},
                       json={"slug": "x", "name": "X"})
    assert resp.status_code in (401, 403)


# --- undoing a skill: DELETE /admin/skills/{id} -------------------------------

def _scratch_skill(db, client, headers) -> str:
    slug = f"zz-scratch-{_sfx()}"
    return client.post("/api/v1/admin/skills", headers=headers,
                       json={"slug": slug, "name": slug}).json()["id"]


def test_an_unused_skill_can_be_deleted(db_session, client):
    """The e2e suites create throwaway gap skills and remove them afterwards. Their demand
    rows go with them through the ON DELETE CASCADE foreign key (Postgres; the SQLite test
    database does not enforce foreign keys, so that half is checked by the e2e cleanup)."""
    headers = _admin_headers(db_session, client)
    skill_id = _scratch_skill(db_session, client, headers)

    resp = client.delete(f"/api/v1/admin/skills/{skill_id}", headers=headers)

    assert resp.status_code == 204
    db_session.expire_all()
    assert db_session.get(SkillNode, uuid.UUID(skill_id)) is None
    assert client.delete(f"/api/v1/admin/skills/{skill_id}", headers=headers).status_code == 404


def test_a_skill_something_depends_on_is_not_deleted(db_session, client):
    """Deleting cascades to mastery, so a tagged lesson or learner evidence blocks it."""
    headers = _admin_headers(db_session, client)
    tagged_id = _scratch_skill(db_session, client, headers)
    tagged = db_session.get(SkillNode, uuid.UUID(tagged_id))
    _publish_lesson_for(db_session, _framework(db_session), tagged, "Tagged Lesson")

    proven_id = _scratch_skill(db_session, client, headers)
    user = _learner(db_session)
    db_session.add(LearnerSkillState(user_id=user.id, skill_id=uuid.UUID(proven_id), attempts=3,
                                     engine_version="t", rule_version="t"))
    db_session.commit()

    for skill_id in (tagged_id, proven_id):
        resp = client.delete(f"/api/v1/admin/skills/{skill_id}", headers=headers)
        assert resp.status_code == 409, resp.text
        assert db_session.get(SkillNode, uuid.UUID(skill_id)) is not None


def test_a_taxonomy_skill_is_not_deleted(db_session, client):
    from app.domains.learning.services import skill_taxonomy
    headers = _admin_headers(db_session, client)
    slug = next(iter(skill_taxonomy.load().skills))
    node = client.post("/api/v1/admin/skills", headers=headers, json={"slug": slug, "name": slug}).json()

    assert client.delete(f"/api/v1/admin/skills/{node['id']}", headers=headers).status_code == 409


def test_skill_deletion_requires_admin(db_session, client):
    user = _learner(db_session)
    tok = client.post("/api/v1/auth/token",
                      json={"email": user.email, "password": PASSWORD}).json()["access_token"]
    resp = client.delete(f"/api/v1/admin/skills/{uuid.uuid4()}", headers={"Authorization": f"Bearer {tok}"})
    assert resp.status_code in (401, 403)


# --- reuse first: what admin is shown BEFORE generating ----------------------

def test_skill_content_recommends_tagging_an_existing_lesson_over_generating(db_session, client):
    """The rule this defends: "reuse first, generate only when a genuine content gap exists".
    An untagged published lesson that already covers the competency is the cheapest supply
    there is — tagging it closes the gap for every waiting learner at zero cost."""
    fw = _framework(db_session)
    skill = skill_repository.upsert_canonical_skill(
        db_session, slug="rag-evaluation", name="RAG Evaluation", description="x")
    db_session.commit()
    # Published, relevant, but nobody tagged it.
    existing = ContentItem(framework_id=fw.id, title="Evaluating RAG pipelines",
                           slug=f"eval-rag-{_sfx()}", status=ContentStatus.published)
    db_session.add(existing)
    db_session.commit()

    resp = client.get(f"/api/v1/admin/skills/{skill.id}/content",
                      headers=_admin_headers(db_session, client))

    body = resp.json()
    assert resp.status_code == 200
    assert body["published"] == [] and body["drafts"] == []
    assert str(existing.id) in {c["id"] for c in body["candidates"]}
    assert body["recommended_action"] == "tag_existing"


def test_skill_content_recommends_generating_only_when_nothing_exists(db_session, client):
    skill = skill_repository.upsert_canonical_skill(
        db_session, slug="zzz-unheard-of-skill", name="Zzz Unheard Of", description="x")
    db_session.commit()

    body = client.get(f"/api/v1/admin/skills/{skill.id}/content",
                      headers=_admin_headers(db_session, client)).json()

    assert body["candidates"] == []
    assert body["recommended_action"] == "generate"


def test_skill_with_published_content_reports_already_covered(db_session, client):
    fw = _framework(db_session)
    skill = skill_repository.upsert_canonical_skill(
        db_session, slug="http-api-design", name="HTTP API Design", description="x")
    _publish_lesson_for(db_session, fw, skill, "Designing Endpoints")

    body = client.get(f"/api/v1/admin/skills/{skill.id}/content",
                      headers=_admin_headers(db_session, client)).json()

    assert body["recommended_action"] == "already_covered"
    assert len(body["published"]) == 1


def test_draft_lesson_for_a_skill_enters_the_normal_pipeline(db_session, client):
    """Created as a DRAFT and tagged — not generated, not published. The existing generate /
    review / publish gates still own everything after this point, which is what keeps
    draft-first, research grounding and the content pool applying to skill-driven content."""
    fw = _framework(db_session)
    skill = skill_repository.upsert_canonical_skill(
        db_session, slug="rag-evaluation", name="RAG Evaluation", description="x")
    db_session.commit()
    headers = _admin_headers(db_session, client)

    resp = client.post(f"/api/v1/admin/skills/{skill.id}/draft-lesson", headers=headers,
                       json={"framework_id": str(fw.id)})

    assert resp.status_code == 201, resp.text
    lesson_id = resp.json()["lesson_id"]
    lesson = db_session.query(ContentItem).filter(ContentItem.id == uuid.UUID(lesson_id)).first()
    assert lesson.status == ContentStatus.draft          # publishing stays an explicit act
    # …and it is already tagged, so publishing alone closes the gap.
    body = client.get(f"/api/v1/admin/skills/{skill.id}/content", headers=headers).json()
    assert lesson_id in {d["id"] for d in body["drafts"]}
    assert body["recommended_action"] == "publish_draft"


def test_draft_lesson_is_canonical_not_learner_specific(db_session, client):
    """No caller passes a learner, and none should: the lesson is created for the COMPETENCY,
    so every learner whose goal needs it picks up the same content once it is published."""
    fw = _framework(db_session)
    skill = skill_repository.upsert_canonical_skill(
        db_session, slug="rag-evaluation", name="RAG Evaluation", description="x")
    db_session.commit()
    a, b = _learner(db_session), _learner(db_session)
    goal_a, _ = _build(db_session, a)
    goal_b, _ = _build(db_session, b)
    headers = _admin_headers(db_session, client)

    lesson_id = client.post(f"/api/v1/admin/skills/{skill.id}/draft-lesson", headers=headers,
                            json={"framework_id": str(fw.id)}).json()["lesson_id"]
    lesson = db_session.query(ContentItem).filter(ContentItem.id == uuid.UUID(lesson_id)).first()
    lesson.status = ContentStatus.published              # admin publishes once
    db_session.commit()

    for goal in (goal_a, goal_b):
        result = goal_path_service.build_path(db_session, goal=goal, now=NOW)
        taught = [i for i in result["path"]
                  if i["action"] == "learn" and i["skill_slug"] == "rag-evaluation"]
        assert taught and taught[0]["lesson_id"] == lesson_id      # the SAME lesson, both learners


def test_candidate_matching_uses_whole_words_not_substrings(db_session, client):
    """Found by the E2E walkthrough, not by a unit test: "rag" matches inside "sto-rag-e", so
    RAG Evaluation was offered "Storage and persistence" as reusable content — and tagging a
    suggestion puts that lesson on EVERY journey needing the skill. A bad shortlist here is a
    content defect, not a cosmetic one."""
    fw = _framework(db_session)
    skill = skill_repository.upsert_canonical_skill(
        db_session, slug="rag-evaluation", name="RAG Evaluation", description="x")
    db_session.commit()
    for title in ("Storage and persistence", "Fragment basics", "SQLAlchemy Models"):
        db_session.add(ContentItem(framework_id=fw.id, title=title, slug=f"{title[:6].lower()}-{_sfx()}",
                                   status=ContentStatus.published))
    real = ContentItem(framework_id=fw.id, title="Evaluating RAG pipelines",
                       slug=f"eval-rag-{_sfx()}", status=ContentStatus.published)
    db_session.add(real)
    db_session.commit()

    body = client.get(f"/api/v1/admin/skills/{skill.id}/content",
                      headers=_admin_headers(db_session, client)).json()

    titles = {c["title"] for c in body["candidates"]}
    assert "Evaluating RAG pipelines" in titles
    assert "Storage and persistence" not in titles
    assert "Fragment basics" not in titles




# --- reuse first, at the size of a path or a whole technology --------------------

def _tech_with_paths(db, tech_name: str, paths: dict[str, list[tuple[str, ContentStatus]]]):
    s = _sfx()
    t = Technology(name=tech_name, slug=f"t-{s}")
    db.add(t)
    db.commit()
    d = Domain(technology_id=t.id, name="Core", slug=f"core-{s}", kind="core")
    db.add(d)
    db.commit()
    lessons = []
    for i, (path_name, rows) in enumerate(paths.items()):
        fw = Framework(domain_id=d.id, name=path_name, slug=f"p{i}-{s}")
        db.add(fw)
        db.commit()
        for title, status in rows:
            lesson = ContentItem(framework_id=fw.id, title=title, slug=f"l-{_sfx()}", status=status)
            db.add(lesson)
            lessons.append(lesson)
        db.commit()
    return t, lessons


def test_skill_content_offers_a_whole_technology_that_teaches_the_skill(db_session, client):
    """Found on a live console: `.NET` sat in Content Gaps as Missing while a published `.NET`
    technology with 6 lessons existed, untagged — and the only fix on offer was tagging lesson
    by lesson. A language-sized skill must be closable at the size of what teaches it."""
    s = _sfx()
    tech, _ = _tech_with_paths(db_session, f"Zeta{s}", {
        "Web APIs": [("Your first controller", ContentStatus.published),
                     ("Routing", ContentStatus.published)],
        "Data": [("Entity basics", ContentStatus.draft)],
    })
    skill = skill_repository.upsert_canonical_skill(db_session, slug=f"zeta{s}", name=f"Zeta{s}", description="x")
    db_session.commit()

    body = client.get(f"/api/v1/admin/skills/{skill.id}/content",
                      headers=_admin_headers(db_session, client)).json()

    offered = {(c["kind"], c["id"]): c for c in body["collections"]}
    tech_row = offered[("technology", str(tech.id))]
    assert (tech_row["lesson_count"], tech_row["published_count"], tech_row["untagged_count"]) == (3, 2, 3)
    # Its paths are not offered a second time underneath it.
    assert not [c for c in body["collections"] if c["kind"] == "path" and c["technology"] == tech.name]
    assert body["recommended_action"] == "tag_existing"


def test_tagging_a_whole_technology_closes_the_gap_once_and_is_idempotent(db_session, client):
    s = _sfx()
    tech, lessons = _tech_with_paths(db_session, f"Zeta{s}", {
        "Web APIs": [("Your first controller", ContentStatus.published)],
        "Data": [("Entity basics", ContentStatus.draft)],
    })
    skill = skill_repository.upsert_canonical_skill(db_session, slug=f"zeta{s}", name=f"Zeta{s}", description="x")
    db_session.commit()
    headers = _admin_headers(db_session, client)

    first = client.post(f"/api/v1/admin/skills/{skill.id}/tag-collection", headers=headers,
                        json={"technology_id": str(tech.id)})
    second = client.post(f"/api/v1/admin/skills/{skill.id}/tag-collection", headers=headers,
                         json={"technology_id": str(tech.id)})

    assert first.status_code == 200, first.text
    assert first.json()["tagged"] == 2 and first.json()["published_now_serving"] == 1
    assert second.json()["tagged"] == 0 and second.json()["already_tagged"] == 2
    body = client.get(f"/api/v1/admin/skills/{skill.id}/content", headers=headers).json()
    assert body["recommended_action"] == "already_covered"
    assert body["collections"] == []          # nothing left to tag
    assert len(body["drafts"]) == 1           # the draft is tagged too, live once published


def test_one_word_path_names_are_not_offered_for_every_skill_containing_them(db_session, client):
    """A path called "Fundamentals" must not be offered for every "... Fundamentals" skill;
    a multi-word path name inside the skill name ("AWS Bedrock" in "AWS Bedrock
    Fundamentals") is a real match."""
    s = _sfx()
    _tech_with_paths(db_session, f"Other{s}", {
        "Fundamentals": [("Intro", ContentStatus.published)],
        f"Quark{s} Bedrock": [("Bedrock intro", ContentStatus.published)],
    })
    skill = skill_repository.upsert_canonical_skill(
        db_session, slug=f"quark{s}-bedrock-fundamentals", name=f"Quark{s} Bedrock Fundamentals", description="x")
    db_session.commit()

    body = client.get(f"/api/v1/admin/skills/{skill.id}/content",
                      headers=_admin_headers(db_session, client)).json()

    names = {c["name"] for c in body["collections"] if c["kind"] == "path"}
    assert f"Quark{s} Bedrock" in names
    assert "Fundamentals" not in names


def test_tag_collection_needs_exactly_one_target(db_session, client):
    skill = skill_repository.upsert_canonical_skill(db_session, slug=f"x{_sfx()}", name="X", description="x")
    db_session.commit()
    resp = client.post(f"/api/v1/admin/skills/{skill.id}/tag-collection",
                       headers=_admin_headers(db_session, client), json={})
    assert resp.status_code in (400, 422)


def test_skill_content_previews_what_a_reuse_would_add(db_session, client):
    """An admin deciding "does this already teach the skill?" needs to see where a candidate
    lives, what it covers and why it was suggested, and what a whole collection holds,
    without leaving the panel."""
    s = _sfx()
    _tech_with_paths(db_session, f"Qux{s}", {
        "Error handling": [(f"Plover{s} exceptions", ContentStatus.published)],
    })
    _tech_with_paths(db_session, f"Plover{s}", {
        "Basics": [(f"Lesson {i}", ContentStatus.published) for i in range(7)],
    })
    skill = skill_repository.upsert_canonical_skill(
        db_session, slug=f"plover{s}", name=f"Plover{s}", description="x")
    db_session.commit()

    body = client.get(f"/api/v1/admin/skills/{skill.id}/content",
                      headers=_admin_headers(db_session, client)).json()

    cand = next(c for c in body["candidates"] if c["title"] == f"Plover{s} exceptions")
    assert cand["path"] == "Error handling" and cand["technology"] == f"Qux{s}"
    assert cand["matched"] == [f"plover{s}"]
    tech = next(c for c in body["collections"] if c["kind"] == "technology")
    assert len(tech["sample"]) == 5 and tech["lesson_count"] == 7


def test_draft_lesson_can_create_its_technology_and_path(db_session, client):
    """Nothing teaches the skill and no fitting path exists: one call creates the technology,
    the path and the tagged draft, instead of a detour through the curriculum console."""
    s = _sfx()
    skill = skill_repository.upsert_canonical_skill(
        db_session, slug=f"wren{s}", name=f"Wren{s}", description="x")
    db_session.commit()
    headers = _admin_headers(db_session, client)

    resp = client.post(f"/api/v1/admin/skills/{skill.id}/draft-lesson", headers=headers,
                       json={"new_technology_name": f"Wren{s}", "new_path_name": "Foundations"})

    assert resp.status_code == 201, resp.text
    tech = db_session.query(Technology).filter(Technology.name == f"Wren{s}").one()
    fw = db_session.query(Framework).filter(Framework.id == uuid.UUID(resp.json()["framework_id"])).one()
    assert fw.name == "Foundations" and fw.domain.technology_id == tech.id
    body = client.get(f"/api/v1/admin/skills/{skill.id}/content", headers=headers).json()
    assert resp.json()["lesson_id"] in {d["id"] for d in body["drafts"]}

    # Same names again (any case) reuse what now exists rather than creating twins.
    again = client.post(f"/api/v1/admin/skills/{skill.id}/draft-lesson", headers=headers,
                        json={"new_technology_name": f"wren{s}".upper(), "new_path_name": "foundations"})
    assert again.status_code == 201, again.text
    assert again.json()["framework_id"] == str(fw.id)
    assert db_session.query(Technology).filter(Technology.name.ilike(f"wren{s}")).count() == 1


def test_draft_lesson_new_path_in_an_existing_technology(db_session, client):
    s = _sfx()
    tech, _ = _tech_with_paths(db_session, f"Kite{s}", {"Basics": []})
    skill = skill_repository.upsert_canonical_skill(
        db_session, slug=f"kite-agents{s}", name=f"Kite agents {s}", description="x")
    db_session.commit()
    headers = _admin_headers(db_session, client)

    resp = client.post(f"/api/v1/admin/skills/{skill.id}/draft-lesson", headers=headers,
                       json={"technology_id": str(tech.id), "new_path_name": "Agents"})

    assert resp.status_code == 201, resp.text
    fw = db_session.query(Framework).filter(Framework.id == uuid.UUID(resp.json()["framework_id"])).one()
    assert fw.name == "Agents" and fw.domain.technology_id == tech.id


def test_draft_lesson_needs_a_path(db_session, client):
    skill = skill_repository.upsert_canonical_skill(
        db_session, slug=f"nopath{_sfx()}", name="No path", description="x")
    db_session.commit()
    resp = client.post(f"/api/v1/admin/skills/{skill.id}/draft-lesson",
                       headers=_admin_headers(db_session, client), json={"new_technology_name": "X"})
    assert resp.status_code in (400, 422)
