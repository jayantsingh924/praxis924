# Praxis924 — the exercise identity contract (Stage 2, Commit 1: tests only).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Slot keys (Stage 2 of preserve-exercise-attempts-on-regeneration) derive an
# exercise's BUSINESS IDENTITY from its position in the plan: exercise type +
# ordinal within that type. That only works while the plan's shape is stable —
# which promotes two values that used to be tuning knobs into a contract:
#
#   * the planner's target count (10, fixed at both workflow call sites)
#   * the capability list and its ORDER (mcq-only; order matters because slots
#     are distributed round-robin across capabilities, so reordering the list
#     re-types every position)
#
# If a test in this file fails, do not "fix the test". You have changed the
# exercise identity contract, and existing learner attempt history is keyed to
# the old shape. Write a migration strategy first (see
# openspec/changes/preserve-exercise-attempts-on-regeneration/design.md, D1).

from app.domains.curriculum.models.content import ExerciseType
from app.domains.curriculum.services.exercise_planner import exercise_planner

CONTRACT_MSG = (
    "Exercise identity contract changed — slot keys are derived from plan shape. "
    "A migration strategy is required before this value moves."
)

# The contract, stated once. 10 is what both generation call sites pass
# (generation_workflow.py — full generate and fill-gaps both use target_count=10).
CONTRACT_TARGET_COUNT = 10
CONTRACT_CAPABILITIES = [ExerciseType.mcq.value]


def _metadata(objectives=None):
    return exercise_planner.validate_metadata({
        "lesson_type": "programming",
        "difficulty": "beginner",
        "learning_objectives": objectives or ["LO1", "LO2", "LO3"],
        "skills": ["coding"],
    })


def _positions(slots):
    """(type, ordinal) parsed back OUT OF the real slot_key (Commit 4 landed) —
    asserting on the shipped identity, not a parallel reimplementation of it."""
    out = []
    for slot in slots:
        etype, variant, ordinal = slot.slot_key.split(".")
        assert etype == slot.exercise_type.value, (
            f"slot_key '{slot.slot_key}' disagrees with exercise_type '{slot.exercise_type.value}'"
        )
        assert variant == "std", (
            "variant segment changed — that re-keys every existing exercise row. " + CONTRACT_MSG
        )
        out.append((slot.exercise_type, int(ordinal)))
    return out


# ── 2.1 / 2.2: the two load-bearing values ──────────────────────────────────

def test_capability_list_and_order_are_pinned():
    meta = _metadata()
    assert meta.exercise_capabilities == CONTRACT_CAPABILITIES, CONTRACT_MSG


def test_target_count_yields_exactly_the_contract_slot_count():
    slots = exercise_planner.plan_exercises(_metadata(), target_count=CONTRACT_TARGET_COUNT)
    assert len(slots) == CONTRACT_TARGET_COUNT, CONTRACT_MSG


def test_workflow_call_sites_pass_the_contract_target_count():
    """The contract lives at the CALL SITES, not in the planner's default (5).
    If someone changes target_count in generation_workflow.py, identity shifts
    even though this file's other tests still pass — so read the source."""
    import inspect
    from app.domains.curriculum.workflows import generation_workflow

    src = inspect.getsource(generation_workflow)
    calls = [line for line in src.splitlines() if "plan_exercises(" in line]
    assert calls, "generation_workflow no longer calls plan_exercises — rewire this contract test"
    for line in calls:
        assert f"target_count={CONTRACT_TARGET_COUNT}" in line, f"{CONTRACT_MSG} Offending call: {line.strip()}"


# ── 2.3: determinism ────────────────────────────────────────────────────────

def test_planner_is_deterministic_for_identical_metadata():
    meta = _metadata()
    a = exercise_planner.plan_exercises(meta, target_count=CONTRACT_TARGET_COUNT)
    b = exercise_planner.plan_exercises(meta, target_count=CONTRACT_TARGET_COUNT)
    assert [(s.exercise_type, s.kind_label, s.objective) for s in a] == \
           [(s.exercise_type, s.kind_label, s.objective) for s in b], (
        "plan_exercises must be a pure function of its inputs — a nondeterministic "
        "plan re-keys learner history on every crash-recovery replay."
    )


def test_objective_rotation_is_stable_round_robin():
    """Objectives map round-robin; the ASSIGNMENT RULE (not the objective text)
    is part of the shape. LLM metadata may phrase objectives differently between
    runs — that is tolerated; slots silently swapping objectives for the same
    input is not."""
    slots = exercise_planner.plan_exercises(_metadata(["A", "B", "C"]), target_count=CONTRACT_TARGET_COUNT)
    expected = ["A", "B", "C", "A", "B", "C", "A", "B", "C", "A"]
    assert [s.objective for s in slots] == expected, CONTRACT_MSG


# ── 2.4 / 2.5: identity positions unique + sequential ───────────────────────

def test_slot_positions_are_unique_within_a_plan():
    slots = exercise_planner.plan_exercises(_metadata(), target_count=CONTRACT_TARGET_COUNT)
    positions = _positions(slots)
    assert len(positions) == len(set(positions)), (
        "Two slots share an identity position — upserting by (lesson_id, slot_key) "
        "would silently overwrite one exercise with the other."
    )


def test_slot_positions_are_sequential_with_no_gaps():
    slots = exercise_planner.plan_exercises(_metadata(), target_count=CONTRACT_TARGET_COUNT)
    by_type: dict = {}
    for etype, ordinal in _positions(slots):
        by_type.setdefault(etype, []).append(ordinal)
    for etype, ordinals in by_type.items():
        assert ordinals == list(range(len(ordinals))), (
            f"{etype}: ordinals {ordinals} have a gap or disorder — a gap becomes a "
            "phantom slot key that no exercise ever fills, and fill-gaps would chase it forever."
        )


def test_single_objective_still_fills_every_slot():
    """Degenerate metadata (validate_metadata guarantees >=1 objective) must not
    shrink the plan — 10 slots is the shape even when every slot shares one objective."""
    slots = exercise_planner.plan_exercises(_metadata(["only"]), target_count=CONTRACT_TARGET_COUNT)
    assert len(slots) == CONTRACT_TARGET_COUNT, CONTRACT_MSG
    assert all(s.objective == "only" for s in slots)
