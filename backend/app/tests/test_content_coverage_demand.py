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


def test_requirements_with_no_canonical_skill_surface_to_admin(db_session):
    """Previously invisible: a JD naming something Praxis does not model produced no gap and
    no demand, so it never reached the content roadmap at all. Observed while verifying the
    demand loop — the first run recorded zero gaps purely because the skill did not exist."""
    fw = _framework(db_session)
    skill_repository.upsert_canonical_skill(
        db_session, slug="http-api-design", name="HTTP API Design", description="x")
    _publish_lesson_for(db_session, fw, skill_repository.get_canonical_by_slug(db_session, "http-api-design"),
                        "Designing Endpoints")
    user = _learner(db_session)
    _build(db_session, user)      # the JD also names RAG skills that do not exist here

    queue = content_demand_service.unmapped_queue(db_session)

    labels = {r["label"].lower() for r in queue}
    assert any("rag" in l for l in labels)
    assert all(r["status"] == "no_skill" for r in queue)
    # Counted by distinct goal, like content demand — not per requirement occurrence.
    assert all(r["demand"] >= 1 for r in queue)


def test_unmapped_demand_follows_active_goals_only(db_session):
    fw = _framework(db_session)
    user = _learner(db_session)
    goal, _ = _build(db_session, user)
    assert content_demand_service.unmapped_queue(db_session)

    goal.status = "archived"
    db_session.commit()

    assert content_demand_service.unmapped_queue(db_session) == []


def test_admin_can_define_a_canonical_skill_and_close_the_loop(db_session, client):
    """The full admin pipeline without any AI generation: define the skill, write the lesson,
    tag it — and every learner journey needing it picks it up on the next recomputation."""
    fw = _framework(db_session)
    user = _learner(db_session)
    goal, before = _build(db_session, user)
    headers = _admin_headers(db_session, client)

    # 1. the skill does not exist -> it is an UNMAPPED requirement, not a content gap
    assert any("rag evaluation" in r["label"].lower()
               for r in content_demand_service.unmapped_queue(db_session))

    # 2. admin defines it
    created = client.post("/api/v1/admin/skills", headers=headers, json={
        "slug": "rag-evaluation", "name": "RAG Evaluation", "description": "Evaluating RAG"})
    assert created.status_code == 201, created.text
    skill_id = created.json()["id"]

    # 3. now the SAME goal reports it as a content gap (skill known, content missing)
    mid = goal_path_service.build_path(db_session, goal=goal, now=NOW)
    assert "rag-evaluation" in _gap_slugs(mid)
    assert "rag-evaluation" in {r["skill_slug"] for r in content_demand_service.demand_queue(db_session)}

    # 4. admin publishes a lesson and tags it
    lesson = ContentItem(framework_id=fw.id, title="Evaluating RAG", slug=f"eval-rag-{_sfx()}",
                         status=ContentStatus.published)
    db_session.add(lesson)
    db_session.commit()
    db_session.refresh(lesson)
    tagged = client.post(f"/api/v1/admin/content/{lesson.id}/skills/{skill_id}", headers=headers)
    assert tagged.status_code == 201, tagged.text

    # 5. the learner's path teaches it, and admin's queues are clear of it
    after = goal_path_service.build_path(db_session, goal=goal, now=NOW)
    assert "rag-evaluation" not in _gap_slugs(after)
    assert any(i["action"] == "learn" and i["skill_slug"] == "rag-evaluation" for i in after["path"])
    assert "rag-evaluation" not in {r["skill_slug"] for r in content_demand_service.demand_queue(db_session)}
    assert after["summary"]["covered_skills"] > before["summary"]["covered_skills"]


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


def test_defining_a_skill_helps_goals_that_already_existed(db_session, client):
    """The retroactive half of the promise. A goal stores its extracted requirements, so
    without late mapping, defining a canonical skill only helped goals created AFTERWARDS —
    the learners whose demand prompted the work would have been the only ones it never
    reached."""
    _framework(db_session)
    user = _learner(db_session)
    goal, _ = _build(db_session, user)
    stored = {r["label"].lower(): r["mapping_status"] for r in (goal.extracted_requirements or [])}
    assert any(v != "mapped" for v in stored.values())

    client.post("/api/v1/admin/skills", headers=_admin_headers(db_session, client),
                json={"slug": "rag-evaluation", "name": "RAG Evaluation"})

    after = goal_path_service.build_path(db_session, goal=goal, now=NOW)
    assert "rag-evaluation" in {r["mapped_skill_slug"] for r in after["requirements"] if r["mapped_skill_slug"]}
    # The stored snapshot is untouched — the mapping is re-derived, not re-extracted, so the
    # requirement the learner confirmed at review time never silently changes.
    db_session.refresh(goal)
    assert {r["label"].lower() for r in (goal.extracted_requirements or [])} == set(stored)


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


def test_defining_a_skill_removes_it_from_the_not_modelled_queue(db_session, client):
    """Observed in the admin UI walkthrough: after "Define skill", the requirement stayed in
    "Not modelled yet" forever, so the button looked like it had done nothing. The goal's
    stored snapshot still said unmapped — and it is never rewritten on purpose, because the
    learner confirmed those requirements. So the re-derivation has to happen on READ, in this
    queue exactly as it already does when a path is rebuilt."""
    _framework(db_session)
    user = _learner(db_session)
    _build(db_session, user)
    labels = {r["label"].lower() for r in content_demand_service.unmapped_queue(db_session)}
    assert any("rag evaluation" in l for l in labels)

    client.post("/api/v1/admin/skills", headers=_admin_headers(db_session, client),
                json={"slug": "rag-evaluation", "name": "RAG Evaluation"})

    after = {r["label"].lower() for r in content_demand_service.unmapped_queue(db_session)}
    assert not any("rag evaluation" in l for l in after)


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


def test_defined_skill_moves_straight_into_the_content_gap_queue(db_session, client):
    """Observed in the admin UI: "Define skill" removed the requirement from "Not modelled yet",
    but the content-gap table above still said nothing was blocked — demand was only recorded on
    the learner's NEXT goal-page load, so a freshly defined skill vanished from both lists."""
    _framework(db_session)
    user = _learner(db_session)
    _build(db_session, user)
    headers = _admin_headers(db_session, client)

    client.post("/api/v1/admin/skills", headers=headers,
                json={"slug": "rag-evaluation", "name": "RAG Evaluation"})
    body = client.get("/api/v1/admin/content-gaps", headers=headers).json()

    assert "rag-evaluation" in {i["skill_slug"] for i in body["items"]}
    assert not any("rag evaluation" in u["label"].lower() for u in body["unmapped"])


def test_one_shared_generic_word_does_not_map_a_requirement(db_session):
    """Observed after defining "Agentic AI": "Applied AI", "Cloud Engineering" and "Software
    Engineering Practices" silently mapped onto it through one shared word ("ai") in their JD
    phrases. A learner asking for Applied AI was then taught Agentic AI, and admin lost the gap."""
    skills = [skill_repository.upsert_canonical_skill(
        db_session, slug="agentic-ai", name="Agentic AI", description="x")]
    db_session.commit()
    best = goal_path_service._best_skill

    assert best(skills, "Applied AI", ["applied AI fluency", "AI/ML and agentic applications"]) is None
    assert best(skills, "Cloud Engineering", ["AI/ML services"]) is None
    # Real matches still resolve: the exact name, a JD term equal to it, or a label containing it.
    assert best(skills, "Agentic AI", []) is skills[0]
    assert best(skills, "AI agents", ["agentic ai"]) is skills[0]
    assert best(skills, "Agentic AI Systems", []) is skills[0]
