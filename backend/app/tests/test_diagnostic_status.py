# Praxis924 — the skill check says what really happened (fix-first-learner-onboarding group 8).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""From the 2026-12-20 audit (F4): a JD learner whose required skills had NO tagged items got
`complete: true`, and the panel said "All set" although Praxis had asked nothing.

D11:
  * `in_progress` while there is an item to ask;
  * `complete` when nothing is left to ask AND at least one required skill is assessed;
  * `nothing_to_assess` when nothing could be asked and nothing is assessed;
  * `complete` is true only for `complete`.

Also pinned: `assessed_count` counts assessed skills even though they leave the list. It used
to count the list only, so it was always 0.
"""
from app.domains.learning.services import diagnostic_service as dx
from app.domains.learning.services.goal_path_service import goal_path_service
from app.tests.test_diagnostic_evidence_contract import JD, _headers, _learner, _world


def _plan(client, h):
    return client.get("/api/v1/diagnostic/plan", headers=h).json()


def _keyed(db, w):
    for exercises in w["items"].values():
        for ex in exercises:
            ex.answer = "right"
    db.commit()


def test_zero_items_is_nothing_to_assess_not_complete(db_session, client):
    w = _world(db_session, items_per_skill=0)
    user = _learner(db_session)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="BE")
    plan = _plan(client, _headers(client, user))
    assert plan["next_item"] is None
    assert plan["status"] == "nothing_to_assess"
    assert plan["complete"] is False
    assert set(plan["unassessable"]) == {"HTTP API Design", "Error Handling"}


def test_items_waiting_is_in_progress(db_session, client):
    w = _world(db_session)
    _keyed(db_session, w)
    user = _learner(db_session)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="BE")
    plan = _plan(client, _headers(client, user))
    assert plan["status"] == "in_progress" and plan["complete"] is False
    assert plan["remaining_count"] == 2


def test_all_assessed_is_complete(db_session, client):
    w = _world(db_session)
    _keyed(db_session, w)
    user = _learner(db_session)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="BE")
    h = _headers(client, user)
    plan = _plan(client, h)
    for _ in range(dx.MAX_ITEMS_PER_SKILL * 2 + 1):
        if plan["next_item"] is None:
            break
        r = client.post("/api/v1/diagnostic/answer", headers=h,
                        json={"exercise_id": plan["next_item"]["exercise_id"], "answer": "right"})
        assert r.status_code == 200, r.text
        plan = r.json()["plan"]
    assert plan["status"] == "complete" and plan["complete"] is True
    assert plan["assessed_count"] == 2
    assert plan["skills"] == []


def test_assessed_skill_leaves_the_list_but_is_counted(db_session, client):
    w = _world(db_session)
    _keyed(db_session, w)
    user = _learner(db_session)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="BE")
    h = _headers(client, user)
    first = _plan(client, h)["next_item"]
    plan = _plan(client, h)
    for _ in range(dx.SETTLING_ANSWERS):
        r = client.post("/api/v1/diagnostic/answer", headers=h,
                        json={"exercise_id": plan["next_item"]["exercise_id"], "answer": "right"}).json()
        plan = r["plan"]
    assert r["skill"]["assessed"] is True, "premise: these answers settle the skill"
    assert first["skill_id"] not in {s["skill_id"] for s in plan["skills"]}
    assert plan["assessed_count"] == 1
    assert plan["status"] == "in_progress"


def test_some_assessed_and_rest_uncheckable_is_complete(db_session, client):
    """Praxis checked what it could; the rest is named, not hidden."""
    w = _world(db_session)
    _keyed(db_session, w)
    # Error Handling has no items any more.
    for ex in w["items"]["error-handling"]:
        db_session.delete(ex)
    db_session.commit()
    user = _learner(db_session)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="BE")
    h = _headers(client, user)
    plan = _plan(client, h)
    for _ in range(dx.MAX_ITEMS_PER_SKILL + 1):
        if plan["next_item"] is None:
            break
        plan = client.post("/api/v1/diagnostic/answer", headers=h, json={
            "exercise_id": plan["next_item"]["exercise_id"], "answer": "right"}).json()["plan"]
    assert plan["status"] == "complete"
    assert plan["unassessable"] == ["Error Handling"]
