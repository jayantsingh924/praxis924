# Praxis924 — ONBOARDING STATE (contract 2026-08-02, §3). Derived, never stored.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""How far through onboarding a learner is — derived from the facts they gave.

    not_started → in_progress → awaiting_roadmap → ready

WHY DERIVED, NOT A STORED STEP NUMBER: the learner may edit goal, track, experience or
weekly commitment from their profile at any time (contract R4). A stored "step 3 of 3"
drifts from the answers the moment they do, and then two things claim to know where the
learner is — which is the exact defect the Journey Authority arc spent three slices
removing. Nothing about *which screen they were on* is durable. The answers are.

WHY `ready` IS SEPARATE FROM `awaiting_roadmap` (owner R3, "never celebrate unverified
work"): onboarding promises a personalised journey. Until the roadmap exists, that promise
is unkept, and the product may not say "you're all set". Onboarding owns the OUTCOME, not
the WORK — the Roadmap Service builds it; this state observes whether it arrived.

This module reads the learner's profile and their roadmap's existence. It writes nothing.
"""
import json

from sqlalchemy.orm import Session

from app.domains.identity.models.user import User

NOT_STARTED = "not_started"
IN_PROGRESS = "in_progress"
# Named for what is PENDING, not for what is done (owner, 2026-08-02). "context_complete"
# described the past; a consumer reading it still had to work out what that meant for the
# learner. "awaiting_roadmap" tells every surface — profile, dashboard, Lucy — exactly what
# is outstanding, so none of them has to guess.
AWAITING_ROADMAP = "awaiting_roadmap"
READY = "ready"

STATES = (NOT_STARTED, IN_PROGRESS, AWAITING_ROADMAP, READY)

# The facts onboarding must collect (contract §3 + owner ruling Q1: weekly commitment is
# REQUIRED — it is the strongest personalisation input, and without it the daily plan and
# the roadmap estimate are both guesses).
#
# `learning_track` is NOT universal (owner correction, 2026-08-26). Praxis has two
# legitimate destination modes: "I want to learn a technology" (learning_track IS the
# destination) and "I want this role / to pass this interview" (the destination is the
# JD/target text collected at step 5 — Mentor OS derives which technologies matter FROM
# the JD, so pre-asking the learner to pick one is asking them to answer their own goal
# before Praxis has read it). Treating it as universally required forced every Interview
# Prep / Job Switch / Certification learner through a technology-picker ("Which track
# should we build around? Python / .NET / JavaScript") that contradicts the product's own
# promise on the very next screen ("paste the JD, Praxis decides"). See
# `GoalPathService.INTENT_SOURCE` — same two-mode split, same reasoning, one layer up.
REQUIRED_FACTS = ("goal", "learning_track", "experience_level", "weekly_commitment")
TECHNOLOGY_GOAL = "skill_enhancement"
_NON_TRACK_FACTS = tuple(f for f in REQUIRED_FACTS if f != "learning_track")


def required_facts(user: User) -> tuple[str, ...]:
    """Which facts THIS learner's goal actually needs. `learning_track` only for a
    technology-learning goal; role/exam-driven goals derive it from their target text."""
    if (user.goal or "") == TECHNOLOGY_GOAL:
        return REQUIRED_FACTS
    return _NON_TRACK_FACTS


# Valid commitment bands (R5). Bands, not hours: a learner picks a shape of week, not a
# number, and the Roadmap Service turns the band into an estimate.
COMMITMENT_BANDS = ("2_3_hrs", "4_6_hrs", "7_10_hrs", "10_plus_hrs")


def _has(user: User, fact: str) -> bool:
    value = getattr(user, fact, None)
    # `experience_level` is an Enum column and non-nullable at the DB level, but a
    # registration default is not an onboarding answer — treat only a real choice as told.
    if isinstance(value, str):
        return bool(value.strip())
    return value is not None


def collected(user: User) -> list[str]:
    """Which required facts the learner has actually given (goal-scoped, see `required_facts`)."""
    return [f for f in required_facts(user) if _has(user, f)]


def missing(user: User) -> list[str]:
    return [f for f in required_facts(user) if not _has(user, f)]


def has_roadmap(user: User) -> bool:
    """Does a generated roadmap actually exist for this learner?

    Deliberately a REAL check on the artifact, not a flag: `onboarding_completed` is a
    claim the client can set, and R3 says the product may not celebrate what it has not
    confirmed. The roadmap lives in `user.roadmap_data` as a JSON string, so "not null" is
    not enough — an empty list, `"null"`, or unparseable junk all mean *no roadmap*, and
    each is reachable when generation half-fails.
    """
    raw = (user.roadmap_data or "").strip()
    if not raw:
        return False
    try:
        parsed = json.loads(raw)
    except (ValueError, TypeError):
        return False
    # roadmap.py persists an envelope ({"_track_slug": ..., "weeks": [...]}) so cached
    # roadmaps can be validated against the learner's current track (P0 fix, 28862e5) --
    # legacy rows and hand-authored test fixtures can still be a bare list. Reading only
    # the bare-list shape here meant every onboarding completion since that fix wrote a
    # roadmap the server itself could never recognise as one: `force_generate_roadmap`
    # returned 200 with real lesson data, but this function still saw a dict where it
    # expected a list, so onboarding_state never reached READY and the wizard reported a
    # false failure ("I couldn't finish building your plan yet") over a roadmap that had
    # actually been built and saved correctly.
    weeks = parsed.get("weeks") if isinstance(parsed, dict) else parsed
    return isinstance(weeks, list) and len(weeks) > 0


def _journey_built(db: Session, user: User) -> bool:
    """Has onboarding's promised journey actually arrived?

    fix-first-learner-onboarding D5 (approved 2026-12-20): with goal authority on, the
    journey IS the goal path, which is computed from the active goal on every read. So an
    active goal means the journey exists, even when it has no lesson yet (that learner
    gets the honest empty journey, not onboarding again). A learner who never had a goal
    predates the goal lifecycle and keeps the old test: a saved roadmap.

    The legacy roadmap is not part of readiness for goal learners any more. Its LLM
    fallback is gone, so a JD learner with no lesson would otherwise never become ready.
    """
    from app.core.config import settings

    if not settings.JOURNEY_GOAL_AUTHORITY or db is None:
        return has_roadmap(user)
    from app.domains.learning.models.goal import GoalTarget

    goals = db.query(GoalTarget.status).filter(GoalTarget.user_id == user.id).all()
    if any(status == "active" for (status,) in goals):
        return True
    if goals:
        # They archived their goal (Redo onboarding). No journey until a new one is set.
        return False
    return has_roadmap(user)


def derive(db: Session, user: User) -> dict:
    """The one derivation. Same facts, same state."""
    done = collected(user)
    if not done:
        state = NOT_STARTED
    elif len(done) < len(required_facts(user)):
        state = IN_PROGRESS
    elif _journey_built(db, user):
        state = READY
    else:
        state = AWAITING_ROADMAP

    return {
        "state": state,
        # Surfaces render the gap, they never recompute it — the same rule every other
        # derived state in this product follows.
        "missing": missing(user),
        "collected": done,
    }
