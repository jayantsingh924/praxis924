# Praxis924 — Mentor OS mastery math (BKT × decay). Pure, no DB, no wall-clock.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The algorithmic heart of the Learner Model (ADR 0019 §5, Spec 2).

Every function here is a PURE function of its inputs — no `now()`, no randomness, no DB
(ADR 0019 INV-C). That purity is what makes `learner_skill_state` rebuildable by replay
(INV-B): applying these updates over a learner's attempt stream in `created_at` order
reproduces the stored state exactly. The repository is the single writer that calls these
(ADR 0019 INV-A); it never lives here.

Bump `ENGINE_VERSION` when the algorithm changes and `rule_version` when the params change
— both are stamped on every state row so a bump triggers recompute-by-replay, never an
in-place mutation (D11 / ADR 0019 §6).
"""
import math
from dataclasses import dataclass

# Algorithm identity (D11). Change ⇒ recompute-by-replay.
ENGINE_VERSION = "bkt-decay-v1"

# Decay constants (SM-2-flavoured; FSRS is the named upgrade path — Spec 2 §4).
SPACED_THRESHOLD_DAYS = 1.0
HALF_LIFE_GROWTH = 1.8
HALF_LIFE_CAP = 180.0
HALF_LIFE_RESET = 1.0
P_L0 = 0.25   # BKT prior for a never-assessed skill


@dataclass(frozen=True)
class BKTParams:
    """BKT parameters. `rule_version` is stamped on the state row (D11)."""
    p_t: float = 0.15   # P(T): learn-on-opportunity (transit)
    p_g: float = 0.25   # P(G): guess
    p_s: float = 0.10   # P(S): slip
    rule_version: str = "mcq-default-v1"


# MCQ: 4-option guess floor. Coding challenge: a pass is not a guess (INV-G, Spec 2 INV-13).
MCQ_PARAMS = BKTParams()
CHALLENGE_PARAMS = BKTParams(p_g=0.05, rule_version="challenge-default-v1")


def bkt_update(p_known: float, correct: bool, params: BKTParams) -> float:
    """One BKT step: observe correct/incorrect, return the new latent P(known).

    Order-dependent Markov update — depends only on the prior `p_known` and this
    observation, which is exactly what makes incremental == in-order replay (INV-B).
    """
    g, s, t = params.p_g, params.p_s, params.p_t
    if correct:
        p_obs = (p_known * (1 - s)) / (p_known * (1 - s) + (1 - p_known) * g)
    else:
        p_obs = (p_known * s) / (p_known * s + (1 - p_known) * (1 - g))
    return p_obs + (1 - p_obs) * t


def update_half_life(half_life_days: float, correct: bool, delta_days: float | None) -> float:
    """Grow decay stability on a *spaced* correct review; reset toward 1 on a wrong answer.

    `delta_days` is time since last practice, computed by the repository from the attempt's
    stored `created_at` (never `now()` — INV-C). None means "first ever attempt on the skill".
    """
    if not correct:
        return HALF_LIFE_RESET
    if delta_days is not None and delta_days >= SPACED_THRESHOLD_DAYS:
        return min(half_life_days * HALF_LIFE_GROWTH, HALF_LIFE_CAP)
    return half_life_days


# --- derived on read (never stored — ADR 0019 INV-H / D28) -------------------

def retrievability(half_life_days: float, delta_days: float | None) -> float:
    """R = exp(-Δt / half_life). 1.0 at Δt≤0 (just practised)."""
    if delta_days is None or delta_days <= 0:
        return 1.0
    return math.exp(-delta_days / half_life_days)


def effective_mastery(p_known: float, half_life_days: float, delta_days: float | None) -> float:
    """What the UI and planner use: latent mastery discounted by how much is retained now."""
    return p_known * retrievability(half_life_days, delta_days)


def certainty(attempts: int, half_life_days: float, delta_days: float | None) -> float:
    """Statistical estimator confidence (NOT self-efficacy — that is a Phase-B human axis).
    0 at attempts=0, → 1 with practice, decays when stale."""
    recency = retrievability(half_life_days, delta_days)
    return (1 - 2 ** (-attempts / 2)) * recency
