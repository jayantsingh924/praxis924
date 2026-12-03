# Praxis924 — Mentor OS Assertion Policy (Spec 3). Pure: state classification + rung gating.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Article II of the Constitution, executable. Turns a learner's derived mastery signals
into (a) a **state** (unknown/weak/developing/strong) and (b) the highest **rung** the
evidence permits — never higher (D6: claim strength ≤ evidence strength).

Pure functions over already-derived values (mastery_service does the decay math). This
service **judges**; it never writes (Spec 3 INV-19). "Not enough data" (the Silent rung)
is a first-class, valid result (D8) — never a fabricated number.
"""
from dataclasses import dataclass

RULE_VERSION = "assertion-policy-v1"   # D11 — bump when thresholds change

# Rung gate thresholds (rule_version-stamped, tunable — Spec 3 D7).
T_FIRM_CERTAINTY = 0.6
T_RECENT = 0.5            # non-stale retrievability floor
MIN_ATTEMPTS_ANY = 3     # below this ⇒ Silent
MIN_DISTINCT_ANY = 2     # "≥2 distinct items"
STRONG_FIRST_TRY = 0.6
CERTAINTY_UNKNOWN = 0.2

# Rungs (D6) — what Lucy may say.
SILENT, SOFT, FIRM, MASTERY = "silent", "soft", "firm", "mastery"
# States (Spec 3 §3).
UNKNOWN, WEAK, DEVELOPING, STRONG = "unknown", "weak", "developing", "strong"


@dataclass(frozen=True)
class Assertion:
    state: str
    rung: str
    provisional: bool   # True while evidence is MCQ-only (can't be Mastery — INV-17)


def classify_state(*, effective_mastery: float, first_try_rate: float, attempts: int, certainty: float) -> str:
    """Spec 3 §3. The memorized clause: high mastery + low first-try ⇒ weak, not strong."""
    if attempts == 0 or certainty < CERTAINTY_UNKNOWN:
        return UNKNOWN
    if effective_mastery < 0.6:
        return WEAK
    if first_try_rate < 0.5:                 # mastery ≥ 0.6 but recall-not-understanding
        return WEAK
    if effective_mastery < 0.8:
        return DEVELOPING
    if first_try_rate >= STRONG_FIRST_TRY:
        return STRONG
    return DEVELOPING                        # high mastery, moderate first-try → not yet strong


def classify(
    *, effective_mastery: float, certainty: float, first_try_rate: float,
    attempts: int, distinct_items: int, retrievability: float, has_non_mcq_evidence: bool = False,
) -> Assertion:
    """The full Assertion Policy: state + the highest rung the evidence earns (D6/D7).

    MCQ-only evidence can never reach Mastery (INV-17) — that rung requires a non-MCQ /
    challenge signal. `has_non_mcq_evidence=False` (the default today) caps at Firm.
    """
    state = classify_state(
        effective_mastery=effective_mastery, first_try_rate=first_try_rate,
        attempts=attempts, certainty=certainty,
    )

    if attempts < MIN_ATTEMPTS_ANY or distinct_items < MIN_DISTINCT_ANY:
        rung = SILENT                        # "not enough data yet" is valid (D8)
    else:
        firm_ok = certainty >= T_FIRM_CERTAINTY and retrievability >= T_RECENT
        if state == STRONG:
            firm_ok = firm_ok and first_try_rate >= STRONG_FIRST_TRY
        if not firm_ok:
            rung = SOFT
        elif has_non_mcq_evidence and state == STRONG:
            rung = MASTERY
        else:
            rung = FIRM                      # MCQ-only caps here (INV-17)

    return Assertion(state=state, rung=rung, provisional=not has_non_mcq_evidence)
