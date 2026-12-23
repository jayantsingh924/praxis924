# Praxis924 — the JOURNEY AUTHORITY (contract 2026-08-02 + Amendment 1).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""One job, and only one:

    For this learner, right now: what is the ONE thing to do next, and where?

Not UI. Not explanation. Not analytics. Not progress calculation. If a future need
does not fit that sentence, it does not belong here.

WHY THIS EXISTS (audit 2026-08-01): two derivations each answered half the question —
`learner_state.resume` (ADR 0021) answers WHICH LESSON via one bit (`id not in
completed`), and `lesson_state_service` answers WHICH RUNG inside a lesson. The ladder
was added second and nothing taught Resume it exists, so no component could answer
"what do I do now?" and six screens each invented an answer. The dashboard's "Continue
Reading" after reading was finished is the clearest symptom: Resume was not WRONG, it
was MUTE — `continue_lesson` is its finest word.

D1 — THIS MODULE TOUCHES NO DATABASE, ON PURPOSE.
It is a pure function over two already-computed inputs. That is not a style choice:
a composer that reads its own facts becomes a third model of "where the learner is",
which is precisely the bug this exists to kill. Purity also makes the owner's
determinism requirement STRUCTURAL rather than merely tested — there is no clock, no
session and no cache in scope, so "same inputs → same output" cannot be violated
without changing the signature.

  Note on time (owner, 2026-08-02: "no timestamps"): taken literally that is
  impossible — `review_due` is inherently a date comparison. The honest form of the
  rule is that time may never enter AMBIENTLY. It arrives as the caller's already-
  resolved `review_due` boolean, never as a clock read in here.

D2 — ONE IMPLEMENTATION, TWO CALL SHAPES.
`for_lesson()` answers "from where I am standing"; `for_journey()` answers "what next,
anywhere". They are two QUESTIONS, not two answers to one question, and may legitimately
differ (standing on lesson 9 while the journey's next act is lesson 5's quiz). Both route
through `_from_ladder`, so the pinned invariant — when the scope IS the learner's current
lesson, both return the same act — holds by construction, not by discipline.

D3 — THE ACT VOCABULARY IS CLOSED. Every act either earns the next rung of this lesson
or moves to another lesson. Adding one is a contract amendment, because an open
vocabulary is how the third model gets back in.

D8 / A4 — This never gates. It ranks. A learner acting against the recommendation is a
NORMAL state, not an error state: there is no "off track", nothing is recorded, and no
caller may consult this to decide whether something is REACHABLE — only how loudly it is
offered.
"""
from dataclasses import dataclass
from typing import Optional

from app.domains.curriculum.services import lesson_state_service as ladder

# ── Acts (D3) — closed. American spelling, matching /practice, practice_service,
# PracticeCallout; the contract's British "practise" was a third spelling waiting to
# happen in a codebase that already shipped five words for one state.
READ_LESSON = "read_lesson"
FINISH_READING = "finish_reading"
# R9 (owner ruling, 2026-08-07): the checkpoint is a canonical step in the learner
# journey, not a UI flourish — so the Authority owns it. Reopening this closed
# vocabulary was an explicit owner decision: "Agar Journey Authority ko hi nahi pata ki
# learner ko next kya karna hai, to phir Authority incomplete hai."
# Named for the CONCEPT (checkpoint), not today's rendering (a two-MCQ "Quick Check").
TAKE_CHECKPOINT = "take_checkpoint"
TAKE_QUIZ = "take_quiz"
REVIEW_ANSWERS = "review_answers"
CONTINUE_PRACTICE = "continue_practice"
NEXT_LESSON = "next_lesson"
NEXT_PATH = "next_path"
REVIEW_DUE = "review_due"
START_TRACK = "start_track"
ALL_CAUGHT_UP = "all_caught_up"
# fix-first-learner-onboarding D5 (approved 2026-12-20): a learner who finished onboarding
# but whose goal has no lesson Praxis can teach yet. Before this act existed such a learner
# got `start_track`, the dashboard sent them back to /onboarding, and onboarding sent them
# straight back: a loop with no way out. `start_track` now means "onboarding is not done",
# and nothing else.
EMPTY_JOURNEY = "empty_journey"

ACTS = (
    READ_LESSON, FINISH_READING, TAKE_CHECKPOINT, TAKE_QUIZ, REVIEW_ANSWERS,
    CONTINUE_PRACTICE,
    NEXT_LESSON, NEXT_PATH, REVIEW_DUE, START_TRACK, ALL_CAUGHT_UP, EMPTY_JOURNEY,
)

# ── Reason codes (A1) — closed. CODES, never sentences: the Authority says WHAT and
# WHY-as-a-code; the Observation Engine renders the human sentence. An act with no
# reason is undebuggable six months later ("why did it say practice?").
LESSON_NOT_OPENED = "LESSON_NOT_OPENED"
READING_NOT_FINISHED = "READING_NOT_FINISHED"
CHECKPOINT_UNATTEMPTED = "CHECKPOINT_UNATTEMPTED"
QUIZ_UNATTEMPTED = "QUIZ_UNATTEMPTED"
WRONG_ANSWERS_UNREVIEWED = "WRONG_ANSWERS_UNREVIEWED"
PRACTICE_NOT_STARTED = "PRACTICE_NOT_STARTED"
PRACTICE_NOT_MASTERED = "PRACTICE_NOT_MASTERED"
MASTERY_EVIDENCE_UNAVAILABLE = "MASTERY_EVIDENCE_UNAVAILABLE"
LESSON_MASTERED = "LESSON_MASTERED"
PATH_COMPLETE = "PATH_COMPLETE"
REVIEW_SCHEDULED = "REVIEW_SCHEDULED"
NO_TRACK_STARTED = "NO_TRACK_STARTED"
NOTHING_DUE = "NOTHING_DUE"
NO_LESSONS_FOR_GOAL = "NO_LESSONS_FOR_GOAL"

REASON_CODES = (
    LESSON_NOT_OPENED, READING_NOT_FINISHED, CHECKPOINT_UNATTEMPTED, QUIZ_UNATTEMPTED,
    WRONG_ANSWERS_UNREVIEWED,
    PRACTICE_NOT_STARTED, PRACTICE_NOT_MASTERED, MASTERY_EVIDENCE_UNAVAILABLE,
    LESSON_MASTERED, PATH_COMPLETE, REVIEW_SCHEDULED, NO_TRACK_STARTED, NOTHING_DUE,
    NO_LESSONS_FOR_GOAL,
)

# ── Certainty (A2) — RULE certainty, never model confidence.
#
# Named `certainty`, NOT `confidence`: `LessonState.confidence` already exists and means
# mastery-evidence strength (provisional | high). Two fields named `confidence` on
# payloads one screen consumes is exactly how this project got five words for one state.
CERTAIN = "certain"        # exactly one act was eligible
COMPETING = "competing"    # more than one was eligible; precedence chose (OQ-2)
ASSUMED = "assumed"        # the act is right, but the evidence to confirm it CANNOT
                           # be obtained — see A3. "We are moving you on because we
                           # cannot measure, not because we measured."
CERTAINTIES = (CERTAIN, COMPETING, ASSUMED)


@dataclass(frozen=True)
class NextAction:
    """The whole output. Frozen: a caller that mutates this is caching a decision."""
    act: str
    #: Where the act happens. None for journey-level acts with no lesson (all_caught_up).
    lesson_id: Optional[str]
    reason_code: str
    certainty: str


def _resume_lesson_id(resume: dict) -> Optional[str]:
    """Pull the lesson id out of an ADR 0021 ancestry node.

    The id lives at `current_lesson.lesson.id` — `ancestry()` returns
    `{technology, domain, framework, path, lesson: {slug, name, id}}`. An earlier version
    of this function guessed `lesson_id` / `id` at the top level and so returned None for
    EVERY real payload, which silently disabled the whole global path. The unit tests did
    not catch it because their fixtures used the invented shape too: a hand-made fixture
    can only ever confirm the author's assumption. The browser run, which used the real
    API, caught it on its first pass.
    """
    cur = (resume or {}).get("current_lesson") or {}
    lid = (cur.get("lesson") or {}).get("id")
    return str(lid) if lid else None


def _from_ladder(state: ladder.LessonState, next_lesson_id: Optional[str]) -> NextAction:
    """The rung → act mapping. The ONLY place it exists.

    Reads `state.state` and `state.facts` — never the database, never a clock.
    """
    facts = state.facts or {}
    here = state.lesson_id

    if state.state == ladder.UNREAD:
        return NextAction(READ_LESSON, here, LESSON_NOT_OPENED, CERTAIN)

    if state.state == ladder.READING:
        # Two different situations share this rung: still reading, or reading is
        # finished but the quiz has not been taken. The facts tell them apart —
        # this is the distinction Resume has no word for, and the reason the
        # dashboard said "Continue Reading" to someone who had finished reading.
        if not facts.get("reading_finished"):
            return NextAction(FINISH_READING, here, READING_NOT_FINISHED, CERTAIN)
        # R9: the checkpoint must be ATTEMPTED before the quiz — never passed. A wrong
        # answer moves the learner on exactly like a right one; blocking on score would
        # turn a confidence check into a second exam, and the quiz is the exam.
        # Membership comes from lesson_state_service (the authority); this reads the
        # fact and never computes it. A lesson with no checkpoint reports True, so
        # nothing new can stall.
        if not facts.get("checkpoint_attempted", True):
            return NextAction(TAKE_CHECKPOINT, here, CHECKPOINT_UNATTEMPTED, CERTAIN)
        return NextAction(TAKE_QUIZ, here, QUIZ_UNATTEMPTED, CERTAIN)

    if state.state == ladder.QUIZ_DONE:
        return NextAction(REVIEW_ANSWERS, here, WRONG_ANSWERS_UNREVIEWED, CERTAIN)

    if state.state == ladder.REVIEWED:
        return NextAction(CONTINUE_PRACTICE, here, PRACTICE_NOT_STARTED, CERTAIN)

    if state.state == ladder.PRACTICED:
        # A3 — "evidence decides", with the branch the owner's rule needs to be
        # implementable. `mastered` requires SKILL evidence, and lesson_state_service
        # deliberately caps untagged lessons at `practiced` (no evidence → no mastery
        # claim, C8). So on an untagged lesson, evidence can never say "enough", and
        # a two-branch rule would loop the learner on practice FOREVER — the exact
        # friction the ruling exists to prevent, inverted.
        if not facts.get("skill_count"):
            return NextAction(NEXT_LESSON, next_lesson_id,
                              MASTERY_EVIDENCE_UNAVAILABLE, ASSUMED)
        return NextAction(CONTINUE_PRACTICE, here, PRACTICE_NOT_MASTERED, CERTAIN)

    # MASTERED — the only rung with nothing left to earn here.
    return NextAction(NEXT_LESSON, next_lesson_id, LESSON_MASTERED, CERTAIN)


def _from_resume(resume: dict, review_due: bool, onboarding_ready: bool = False) -> NextAction:
    """Journey-level fallback: no lesson is in progress, so Resume decides where next.

    `onboarding_ready` arrives already resolved by the caller (D1: no database here).
    """
    reason = (resume or {}).get("resume_reason")
    lid = _resume_lesson_id(resume)

    if reason == "empty_journey":
        return NextAction(EMPTY_JOURNEY, None, NO_LESSONS_FOR_GOAL, CERTAIN)
    if reason == "track_start":
        # `start_track` sends the learner to /onboarding. That is only right while
        # onboarding is unfinished; for a ready learner it is the loop D5 removes.
        if onboarding_ready:
            return NextAction(EMPTY_JOURNEY, None, NO_LESSONS_FOR_GOAL, CERTAIN)
        return NextAction(START_TRACK, lid, NO_TRACK_STARTED, CERTAIN)
    if reason == "next_in_path":
        return NextAction(NEXT_LESSON, lid, PATH_COMPLETE, CERTAIN)
    if reason == "next_path":
        return NextAction(NEXT_PATH, lid, PATH_COMPLETE, CERTAIN)
    if reason == "review_due":
        return NextAction(REVIEW_DUE, lid, REVIEW_SCHEDULED, CERTAIN)
    if reason == "all_caught_up":
        # A due review with nothing else outstanding IS the next act.
        if review_due:
            return NextAction(REVIEW_DUE, lid, REVIEW_SCHEDULED, CERTAIN)
        return NextAction(ALL_CAUGHT_UP, None, NOTHING_DUE, CERTAIN)
    # `continue_lesson` without a ladder to read: the caller failed to supply the
    # current lesson's state. Answer honestly rather than inventing a rung.
    return NextAction(READ_LESSON, lid, LESSON_NOT_OPENED, CERTAIN) if lid else \
        NextAction(ALL_CAUGHT_UP, None, NOTHING_DUE, CERTAIN)


def for_lesson(
    state: ladder.LessonState,
    resume: Optional[dict] = None,
) -> NextAction:
    """SCOPED call — "from where I am standing".

    `resume` supplies only the target for a `next_lesson` act; it never changes WHICH
    act is chosen, so a surface may pass None and still get a correct rung answer.
    """
    return _from_ladder(state, _resume_lesson_id(resume or {}))


def for_journey(
    resume: dict,
    current: Optional[ladder.LessonState] = None,
    review_due: bool = False,
    onboarding_ready: bool = False,
) -> NextAction:
    """GLOBAL call — "what next, anywhere".

    OQ-2 is implemented HERE, visibly, rather than left implicit in Resume's if-order:
    an in-progress lesson beats a due review, because interrupting a lesson to service
    a review queue destroys retention. The fact that the choice was CONTESTED is not
    hidden — it surfaces as `certainty: competing`, which is what makes the ruling
    auditable later instead of folklore.
    """
    if current is not None and current.state != ladder.MASTERED:
        action = _from_ladder(current, _resume_lesson_id(resume))
        if review_due:
            return NextAction(action.act, action.lesson_id, action.reason_code, COMPETING)
        return action
    return _from_resume(resume, review_due, onboarding_ready)
