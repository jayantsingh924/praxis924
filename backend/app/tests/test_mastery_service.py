# Praxis924 — Mentor OS mastery math tests (ADR 0019 §5, pure BKT × decay).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Hand-computed known values pin the BKT × decay math (ADR 0019 INV-C). These are the
fixtures a future engine change must reproduce or deliberately bump ENGINE_VERSION for."""
import math

import pytest

from app.domains.learning.services import mastery_service as ms


# --- BKT update (known values) ---------------------------------------------

def test_bkt_correct_from_prior_mcq():
    # p=0.25, correct, MCQ(G=0.25,S=0.10,T=0.15):
    # p_obs = .25*.9 / (.25*.9 + .75*.25) = .5454545 ; p' = p_obs + (1-p_obs)*.15
    assert ms.bkt_update(0.25, True, ms.MCQ_PARAMS) == pytest.approx(0.6136363, abs=1e-6)


def test_bkt_wrong_from_prior_mcq():
    # p=0.25, wrong: p_obs = .25*.1 / (.25*.1 + .75*.75) = .0425531 ; p' = .1861702
    assert ms.bkt_update(0.25, False, ms.MCQ_PARAMS) == pytest.approx(0.1861702, abs=1e-6)


def test_bkt_correct_challenge_beats_mcq():
    # A passed coding challenge (G=0.05) is not a guess — it moves p_known MORE than an MCQ.
    mcq = ms.bkt_update(0.25, True, ms.MCQ_PARAMS)
    chal = ms.bkt_update(0.25, True, ms.CHALLENGE_PARAMS)
    assert chal == pytest.approx(0.8785714, abs=1e-6)
    assert chal > mcq   # INV-G / Spec 2 INV-13


def test_bkt_is_monotonic_under_repeated_correct():
    p = ms.P_L0
    prev = p
    for _ in range(5):
        p = ms.bkt_update(p, True, ms.MCQ_PARAMS)
        assert p > prev and p < 1.0
        prev = p


def test_bkt_deterministic():
    # Same inputs → same output, always (INV-C: no now()/random).
    a = ms.bkt_update(0.42, True, ms.MCQ_PARAMS)
    b = ms.bkt_update(0.42, True, ms.MCQ_PARAMS)
    assert a == b


# --- half-life / decay stability -------------------------------------------

def test_half_life_grows_on_spaced_correct():
    assert ms.update_half_life(2.0, True, delta_days=1.5) == pytest.approx(2.0 * 1.8)


def test_half_life_unchanged_on_same_day_correct():
    assert ms.update_half_life(2.0, True, delta_days=0.2) == 2.0


def test_half_life_resets_on_wrong():
    assert ms.update_half_life(50.0, False, delta_days=10.0) == ms.HALF_LIFE_RESET


def test_half_life_capped():
    assert ms.update_half_life(150.0, True, delta_days=2.0) == ms.HALF_LIFE_CAP


def test_half_life_first_attempt_no_delta():
    # delta None (first ever attempt): a correct answer cannot be "spaced", so no growth.
    assert ms.update_half_life(1.0, True, delta_days=None) == 1.0


# --- derived on read (decay) ------------------------------------------------

def test_retrievability_full_when_fresh():
    assert ms.retrievability(5.0, None) == 1.0
    assert ms.retrievability(5.0, 0.0) == 1.0


def test_retrievability_decays():
    assert ms.retrievability(1.0, 1.0) == pytest.approx(math.exp(-1))


def test_effective_mastery_discounts_by_retention():
    assert ms.effective_mastery(0.8, 1.0, 1.0) == pytest.approx(0.8 * math.exp(-1))


def test_certainty_zero_at_no_attempts_and_grows():
    assert ms.certainty(0, 1.0, None) == 0.0
    assert ms.certainty(10, 1.0, None) > ms.certainty(2, 1.0, None)


def test_certainty_decays_when_stale():
    fresh = ms.certainty(10, 1.0, None)
    stale = ms.certainty(10, 1.0, 5.0)
    assert stale < fresh
