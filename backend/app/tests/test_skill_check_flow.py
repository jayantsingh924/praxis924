# Praxis924 — the skill check really shapes the plan, and shows its work.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Owner report, 2026-12-30: the check asked question after question without saying how many
were left or what was right, and nothing showed what it changed.

Under that sat two faults. A skill's check ended after ONE answer, and one right answer can
never take a lesson off a plan, so the promise on the card ("anything you already know drops off
your plan") was never kept. And a proven skill went back to "to learn" within a day, because the
plan was judged on decayed mastery.
"""
from datetime import datetime, timedelta, timezone

import pytest

from app.domains.learning.repositories.mastery_repository import mastery_repository
from app.domains.learning.services import diagnostic_service as dx
from app.domains.learning.services.goal_path_service import goal_path_service
from app.tests.test_diagnostic_evidence_contract import JD, _headers, _learner, _world

RIGHT, WRONG, DONT_KNOW = "right", "wrong", None


@pytest.fixture
def check(db_session, client):
    """A learner with a two-skill goal, and a helper that answers the next question."""
    w = _world(db_session)
    for exercises in w["items"].values():
        for ex in exercises:
            ex.answer, ex.solution = "right", "because"
    db_session.commit()
    user = _learner(db_session)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="BE")
    h = _headers(client, user)

    class Check:
        db, learner, world = db_session, user, w

        def plan(self):
            return client.get("/api/v1/diagnostic/plan", headers=h).json()

        def results(self):
            return client.get("/api/v1/diagnostic/results", headers=h).json()

        def path(self):
            return client.get("/api/v1/goal-path/current", headers=h).json()

        def post(self, exercise_id, answer):
            return client.post("/api/v1/diagnostic/answer", headers=h,
                               json={"exercise_id": exercise_id, "answer": answer})

        def answer(self, *answers):
            for a in answers:
                r = self.post(self.plan()["next_item"]["exercise_id"], a)
                assert r.status_code == 200, r.text
            return r.json()

    return Check()


@pytest.mark.parametrize("answers, status", [
    ([RIGHT, RIGHT], "already_strong"),
    ([WRONG, RIGHT, RIGHT], "already_strong"),
    ([RIGHT, WRONG, RIGHT], "needs_validation"),
    ([RIGHT, WRONG, WRONG], "needs_learning"),
    ([WRONG, WRONG], "needs_learning"),
    ([DONT_KNOW], "needs_learning"),
    ([RIGHT, DONT_KNOW], "needs_learning"),
])
def test_answers_decide_the_skill_and_then_the_questions_stop(check, answers, status):
    first = check.plan()["next_item"]["skill_id"]
    for i, a in enumerate(answers):
        assert check.plan()["next_item"]["skill_id"] == first, f"stopped early, after {i} answers"
        check.answer(a)
    assert check.plan()["next_item"]["skill_id"] != first, "kept asking after the skill was settled"
    assert {g["skill_id"]: g["status"] for g in check.path()["gaps"]}[first] == status


def test_a_proven_skill_takes_its_lessons_off_the_plan(check):
    before = [i["lesson_title"] for i in check.path()["path"]]
    check.answer(RIGHT, RIGHT)
    after = check.path()
    gone = after["skipped"][0]["removed_lessons"]
    assert len(gone) == 1 and gone[0]["title"] in before
    assert gone[0]["title"] not in [i["lesson_title"] for i in after["path"]]
    assert after["summary"]["removed_lessons"] == 1


def test_a_proven_skill_is_still_proven_days_later(check):
    """With decay the plan put these lessons back about five hours after the check."""
    check.answer(RIGHT, RIGHT, WRONG, WRONG)
    goal = goal_path_service.active_for_user(check.db, check.learner.id)
    now = datetime.now(timezone.utc)
    today, *later = [
        [g["status"] for g in goal_path_service.build_path(check.db, goal=goal, now=now + timedelta(days=d))["gaps"]]
        for d in (0, 1, 30)]
    assert sorted(today) == ["already_strong", "needs_learning"]
    assert all(statuses == today for statuses in later)


def test_a_finished_check_is_not_reopened_by_time(check, monkeypatch):
    check.answer(RIGHT, RIGHT, WRONG, WRONG)
    from app.domains.learning.api import diagnostic as api
    monkeypatch.setattr(api, "_now", lambda: datetime.now(timezone.utc) + timedelta(days=30))
    assert check.plan()["status"] == "complete"


def test_the_plan_says_how_far_along_the_learner_is(check):
    p = check.plan()
    assert p["progress"] == {"skills_done": 0, "skills_total": 2, "answered": 0, "correct": 0,
                             "left_min": 4, "left_max": 6}
    assert (p["current"]["question_number"], p["current"]["questions_max"]) == (1, 3)

    p = check.answer(RIGHT)["plan"]
    assert (p["current"]["question_number"], p["current"]["questions_max"]) == (2, 3)
    assert (p["progress"]["left_min"], p["progress"]["left_max"]) == (3, 5)

    p = check.answer(RIGHT)["plan"]
    assert (p["progress"]["skills_done"], p["progress"]["skills_total"]) == (1, 2)
    assert (p["progress"]["answered"], p["progress"]["correct"]) == (2, 2)

    p = check.answer(DONT_KNOW)["plan"]
    assert p["status"] == "complete" and p["progress"]["left_max"] == 0


def test_an_answer_says_what_was_right_and_why(check):
    r = check.answer(WRONG)
    assert (r["is_correct"], r["correct_answer"], r["solution"]) == (False, "right", "because")
    assert r["skill_result"] is None, "one answer is not a verdict"
    done = check.answer(WRONG)["skill_result"]
    assert (done["status"], done["correct"], done["asked"]) == ("needs_learning", 0, 2)


def test_one_question_counts_once(check):
    """A double click sends the same answer twice."""
    item = check.plan()["next_item"]["exercise_id"]
    assert check.post(item, RIGHT).status_code == 200
    assert check.post(item, RIGHT).status_code == 422
    assert check.plan()["progress"]["answered"] == 1


def test_results_show_every_answer_and_what_changed(check):
    assert check.results()["skills"] == []
    check.answer(RIGHT, RIGHT, WRONG, DONT_KNOW)
    r = check.results()
    assert (r["answered"], r["correct"], r["removed_lessons"]) == (4, 2, 1)
    proven, gap = sorted(r["skills"], key=lambda s: s["status"])
    assert (proven["status"], proven["correct"], proven["asked"]) == ("already_strong", 2, 2)
    assert len(proven["removed_lessons"]) == 1 and proven["kept_lessons"] == []
    assert gap["status"] == "needs_learning" and len(gap["kept_lessons"]) == 1
    assert [q["your_answer"] for q in gap["questions"]] == ["wrong", None]
    assert all(q["correct_answer"] == "right" for q in gap["questions"])
    assert proven["settled"] and gap["settled"] and not gap["practised_since"]


def test_practice_evidence_closes_the_check_for_that_skill(check):
    """ADR 0032 D1: a check never adds to, or takes from, what practice has shown."""
    check.answer(RIGHT)
    item = check.plan()["next_item"]
    skill = next(s for s in check.world["skills"].values() if str(s.id) == item["skill_id"])
    mastery_repository.apply_attempt_evidence(
        check.db, user_id=check.learner.id, skill_id=skill.id, correct=True,
        at=datetime.now(timezone.utc), is_first_attempt_on_item=True)
    check.db.commit()
    assert check.plan()["next_item"]["skill_id"] != item["skill_id"]
    assert check.post(item["exercise_id"], WRONG).status_code == 422
    assert check.results()["skills"][0]["practised_since"] is True


def test_questions_run_out_before_the_skill_is_settled(check):
    first = check.plan()["next_item"]["skill_id"]
    slug = next(k for k, s in check.world["skills"].items() if str(s.id) == first)
    for ex in check.world["items"][slug][1:]:
        check.db.delete(ex)
    check.db.commit()
    assert check.plan()["current"]["questions_max"] == 1
    check.answer(RIGHT)
    p = check.plan()
    assert p["next_item"]["skill_id"] != first
    assert (p["progress"]["skills_done"], p["unassessable"]) == (1, [])
    assert dx.MAX_ITEMS_PER_SKILL == 3


def test_the_check_earns_no_xp_streak_or_activity(check):
    """ADR 0032 D3: the learner was asked, they did not study."""
    from app.domains.learning.repositories.progress_repository import progress_repository
    from app.domains.learning.services import learner_state, velocity_service

    check.answer(RIGHT, RIGHT)
    db, uid = check.db, check.learner.id
    summary = progress_repository.summary(db, uid)
    # Active days, not the streak: SQLite returns dates as text, so a streak is always 0 here.
    # The streak itself is checked on Postgres by e2e/skill-check.spec.ts.
    assert (summary["exercises_attempted"], summary["active_days"]) == (0, 0)
    assert learner_state.xp(db, uid)["xp"] == 0
    since = datetime.now(timezone.utc) - timedelta(days=30)
    assert not velocity_service._study_days(db, uid, since)

    # The same answer given while practising counts as before.
    exercise = next(iter(check.world["items"].values()))[0]
    progress_repository.record_attempt(
        db, user_id=uid, exercise_id=exercise.id, lesson_id=None, is_correct=True, answer="right")
    assert learner_state.xp(db, uid)["xp"] == learner_state.XP_PER_CORRECT
    assert progress_repository.summary(db, uid)["active_days"] == 1


def test_two_requests_building_todays_plan_share_one(check, monkeypatch):
    """Every answer clears today's plan, and the dashboard then asks for it several times at once."""
    from app.domains.learning.models.learner_daily_plan import LearnerDailyPlan
    from app.domains.learning.services.planner_service import planner_service

    db, uid, now = check.db, check.learner.id, datetime.now(timezone.utc)

    def other_request_wins(*_):
        db.add(LearnerDailyPlan(user_id=uid, plan_date=now.date(), items=[], est_minutes=7,
                                engine_version="x", rule_version="x"))
        db.commit()
        return []

    monkeypatch.setattr(planner_service, "_build_items", other_request_wins)
    assert planner_service.get_or_build_plan(db, uid, now).est_minutes == 7
    assert db.query(LearnerDailyPlan).filter(LearnerDailyPlan.user_id == uid).count() == 1
