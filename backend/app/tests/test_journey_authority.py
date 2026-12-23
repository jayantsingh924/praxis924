# Praxis924 — Journey Authority contract pins (2026-08-02 + Amendment 1).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""These tests pin the contract, not the implementation.

No database and no fixtures on purpose: the Authority is a pure function over two
already-computed inputs (D1). If a future change makes these tests need a Session or a
clock, that change has reintroduced the third model the component exists to prevent —
the failing import IS the alarm.
"""
import pytest

from app.domains.learning.services import journey_authority as ja
from app.domains.curriculum.services import lesson_state_service as ladder


def _state(state, **facts):
    """A LessonState with the facts the Authority actually reads."""
    base = {
        "reading_finished": False, "gradeable_total": 4, "gradeable_attempted": 0,
        "wrong_answers": 0, "reviewed_at": None, "skill_count": 2,
    }
    base.update(facts)
    return ladder.LessonState(
        lesson_id="L1", state=state, confidence="", challenge_proven=False, facts=base,
    )


# The REAL ADR 0021 ancestry shape. These fixtures used to say {"lesson_id": "L1"} — a
# shape no endpoint has ever returned — so they confirmed the author's guess instead of
# the contract, and a bug that disabled the entire global path passed 20 green tests.
# The browser acceptance run caught it on its first pass. Fixtures must mirror the
# producer, or they only test the test.
RESUME = {"resume_reason": "continue_lesson",
          "current_lesson": {"lesson": {"id": "L1", "slug": "l1", "name": "Lesson 1"}}}
RESUME_NEXT = {"resume_reason": "next_in_path",
               "current_lesson": {"lesson": {"id": "L2", "slug": "l2", "name": "Lesson 2"}}}


# ── D3: the rung → act mapping ──────────────────────────────────────────────────

@pytest.mark.parametrize("state,facts,act,reason", [
    (ladder.UNREAD, {}, ja.READ_LESSON, ja.LESSON_NOT_OPENED),
    (ladder.READING, {"reading_finished": False}, ja.FINISH_READING, ja.READING_NOT_FINISHED),
    (ladder.READING, {"reading_finished": True}, ja.TAKE_QUIZ, ja.QUIZ_UNATTEMPTED),
    (ladder.QUIZ_DONE, {}, ja.REVIEW_ANSWERS, ja.WRONG_ANSWERS_UNREVIEWED),
    (ladder.REVIEWED, {}, ja.CONTINUE_PRACTICE, ja.PRACTICE_NOT_STARTED),
    (ladder.PRACTICED, {}, ja.CONTINUE_PRACTICE, ja.PRACTICE_NOT_MASTERED),
    (ladder.MASTERED, {}, ja.NEXT_LESSON, ja.LESSON_MASTERED),
])
def test_every_rung_maps_to_one_act(state, facts, act, reason):
    a = ja.for_lesson(_state(state, **facts), RESUME_NEXT)
    assert (a.act, a.reason_code) == (act, reason)


def test_reading_finished_is_the_distinction_resume_cannot_make():
    """The dashboard's "Continue Reading" bug, pinned.

    Both of these are ladder rung `reading`, and Resume calls both `continue_lesson` —
    its finest word. Only the facts separate "still reading" from "the quiz is what is
    pending", and getting that wrong is what the walkthrough caught.
    """
    assert ja.for_lesson(_state(ladder.READING, reading_finished=False)).act == ja.FINISH_READING
    assert ja.for_lesson(_state(ladder.READING, reading_finished=True)).act == ja.TAKE_QUIZ


def test_act_and_reason_vocabularies_stay_closed():
    """D3/A1: adding a value is a contract amendment, not a code change.

    AMENDED ONCE (owner ruling R9, 2026-08-07): `take_checkpoint` was added, taking the
    vocabulary from 10 acts to 11 and 12 reason codes to 13. The owner reopened it
    deliberately, and the reasoning is the reason this test exists rather than a number:

        "R9 ek UI behavior nahi hai. Ye learner journey ka canonical step hai. Agar
         Journey Authority ko hi nahi pata ki learner ko next kya karna hai, to phir
         Authority incomplete hai."

    AMENDED TWICE (owner approval of OpenSpec `fix-first-learner-onboarding` D5,
    2026-12-20): `empty_journey` + `NO_LESSONS_FOR_GOAL`, taking 11 acts to 12 and 13
    reason codes to 14. A ready learner whose goal has no lesson used to get
    `start_track`, which sent them to /onboarding, which sent them back: a loop. The new
    act is the honest answer for that state; `start_track` now means only "onboarding
    is unfinished".

    This counter failing is CORRECT behaviour for any unsanctioned addition. Do not bump
    it to make a build green — an act added without a ruling is the defect it catches.
    """
    assert len(ja.ACTS) == 12 and len(set(ja.ACTS)) == 12
    assert len(ja.REASON_CODES) == 14 and len(set(ja.REASON_CODES)) == 14
    assert ja.EMPTY_JOURNEY in ja.ACTS
    assert ja.NO_LESSONS_FOR_GOAL in ja.REASON_CODES
    assert set(ja.CERTAINTIES) == {"certain", "competing", "assumed"}
    # The amendment itself, pinned: R9's step exists and sits between reading and quiz.
    assert ja.TAKE_CHECKPOINT in ja.ACTS
    assert ja.CHECKPOINT_UNATTEMPTED in ja.REASON_CODES


# ── R9: the checkpoint step (owner ruling, 2026-08-07) ─────────────────────────

def test_finished_reading_goes_to_the_checkpoint_before_the_quiz():
    """R9: attempted, not passed. The checkpoint sits between the declaration and the
    quiz, so a learner who says "I've finished reading" is asked to check their
    understanding before being assessed on it."""
    a = ja.for_lesson(_state(ladder.READING, reading_finished=True, checkpoint_attempted=False), RESUME_NEXT)
    assert a.act == ja.TAKE_CHECKPOINT
    assert a.reason_code == ja.CHECKPOINT_UNATTEMPTED


def test_attempted_checkpoint_releases_the_quiz_even_when_answered_wrong():
    """The gate is ATTEMPTED, never PASSED (R9). `checkpoint_attempted` is true once every
    checkpoint exercise has an attempt — correctness is not consulted here at all, because
    blocking on a wrong answer would turn a confidence check into a second exam."""
    a = ja.for_lesson(_state(ladder.READING, reading_finished=True, checkpoint_attempted=True), RESUME_NEXT)
    assert a.act == ja.TAKE_QUIZ


def test_a_lesson_with_no_checkpoint_is_never_stalled_by_the_new_step():
    """Absent fact ⇒ treated as satisfied. A lesson with no checkpoint exercises must not
    acquire an unclearable gate the moment R9 ships."""
    a = ja.for_lesson(_state(ladder.READING, reading_finished=True), RESUME_NEXT)
    assert a.act == ja.TAKE_QUIZ


# ── A3: the untagged branch — the regression the owner's rule needs ─────────────

def test_untagged_practiced_lesson_moves_on_instead_of_looping_forever():
    """`mastered` needs skill evidence and untagged lessons are capped at `practiced`,
    so a two-branch "evidence decides" rule would tell an untagged learner to practise
    for the rest of their life. This is that loop, pinned shut."""
    a = ja.for_lesson(_state(ladder.PRACTICED, skill_count=0), RESUME_NEXT)
    assert a.act == ja.NEXT_LESSON
    assert a.reason_code == ja.MASTERY_EVIDENCE_UNAVAILABLE
    assert a.lesson_id == "L2", "must point at the NEXT lesson, not the one just left"


def test_moving_on_without_evidence_is_labelled_assumed_not_certain():
    """A2 is what makes A3 honest: "we are moving you on because we cannot measure,
    not because we measured". Without this the system would state a decision it never
    earned, which is the C8 over-claim in its purest form."""
    assert ja.for_lesson(_state(ladder.PRACTICED, skill_count=0)).certainty == ja.ASSUMED
    assert ja.for_lesson(_state(ladder.PRACTICED, skill_count=3)).certainty == ja.CERTAIN
    assert ja.for_lesson(_state(ladder.MASTERED)).certainty == ja.CERTAIN


# ── D2: one implementation, two call shapes ────────────────────────────────────

def test_global_and_scoped_agree_on_the_current_lesson():
    """The pinned invariant. If this fails, two composers have grown back."""
    for state in (ladder.UNREAD, ladder.READING, ladder.QUIZ_DONE, ladder.REVIEWED,
                  ladder.PRACTICED):
        cur = _state(state)
        assert ja.for_journey(RESUME, cur) == ja.for_lesson(cur, RESUME)


def test_global_and_scoped_may_differ_when_standing_elsewhere():
    """Two QUESTIONS, not two answers to one: standing on an unread lesson while the
    journey's next act is the current lesson's quiz is correct, not a contradiction."""
    here = _state(ladder.UNREAD)
    current = _state(ladder.READING, reading_finished=True)
    assert ja.for_lesson(here).act == ja.READ_LESSON
    assert ja.for_journey(RESUME, current).act == ja.TAKE_QUIZ


# ── OQ-2: the in-progress lesson beats a due review, and says it was contested ──

def test_in_progress_lesson_beats_a_due_review_and_is_marked_competing():
    a = ja.for_journey(RESUME, _state(ladder.READING, reading_finished=True), review_due=True)
    assert a.act == ja.TAKE_QUIZ, "interrupting a lesson to service a review queue destroys retention"
    assert a.certainty == ja.COMPETING, "the choice was contested; hiding that makes the ruling folklore"


def test_a_due_review_wins_when_nothing_is_in_progress():
    a = ja.for_journey({"resume_reason": "all_caught_up"}, None, review_due=True)
    assert (a.act, a.reason_code) == (ja.REVIEW_DUE, ja.REVIEW_SCHEDULED)


def test_all_caught_up_names_no_lesson():
    a = ja.for_journey({"resume_reason": "all_caught_up"}, None, review_due=False)
    assert (a.act, a.lesson_id) == (ja.ALL_CAUGHT_UP, None)


# ── The owner's determinism requirement (2026-08-02) ───────────────────────────

def test_deterministic_over_its_inputs():
    """Same inputs → same output, always. Purity makes this structural: there is no
    session and no clock in scope, so the only way to break it is to change the
    signature — which this test would then fail to compile against."""
    cur = _state(ladder.REVIEWED)
    first = ja.for_journey(RESUME, cur, review_due=False)
    for _ in range(50):
        assert ja.for_journey(RESUME, cur, review_due=False) == first
        assert ja.for_lesson(cur, RESUME) == ja.for_lesson(cur, RESUME)


def test_authority_holds_no_state_and_reads_no_clock():
    """D1 + the determinism rule, enforced against the source rather than behaviour —
    a cache or a `datetime.now()` added later would still pass a behavioural test on a
    fast machine."""
    import inspect
    src = inspect.getsource(ja)
    for forbidden in ("datetime.now", "date.today", "time.time", "Session", "db.query"):
        assert forbidden not in src, f"the Authority must not reference {forbidden}"


def test_the_result_cannot_be_mutated_into_a_cache():
    a = ja.for_lesson(_state(ladder.REVIEWED))
    with pytest.raises(Exception):
        a.act = ja.NEXT_LESSON  # type: ignore[misc]


# ── A4 / D8: it ranks, it never gates ──────────────────────────────────────────

def test_it_never_reports_that_something_is_unreachable():
    """A4: a learner who navigates elsewhere is a NORMAL state. The Authority answers
    about wherever they are standing and never returns a "blocked"/"locked" verdict —
    there is no such act, and there is no such reason code."""
    for act in ja.ACTS:
        assert "lock" not in act and "block" not in act
    for code in ja.REASON_CODES:
        assert "LOCK" not in code and "BLOCK" not in code and "OFF_TRACK" not in code


def test_resume_lesson_id_reads_the_real_ancestry_shape():
    """Pins the shape itself, not just the behaviour. `ancestry()` nests the id under
    `lesson`; anything flatter is a fixture someone invented."""
    assert ja._resume_lesson_id(RESUME) == "L1"
    assert ja._resume_lesson_id({"current_lesson": {"lesson_id": "L1"}}) is None
    assert ja._resume_lesson_id({"current_lesson": None}) is None
    assert ja._resume_lesson_id({}) is None
