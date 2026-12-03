# Praxis924 — tests for the per-lesson research opt-out (research-grounding-admin-ui, Group 2).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# ONE property dominates this file: **absent is not false.**
#
# `use_research` is tri-state — NULL "never specified", True "research-backed", False
# "standard" — and the whole compatibility guarantee lives in the first state. 24 of 25
# Learning Paths have no research pack, so a flag that defaulted to False would be
# invisible on all of them and a silent regression on the one with a pack. That is the
# highest-blast-radius mistake available in this change, and it is the kind that passes
# every test written only in the harmful direction, so the "flag absent" assertions here
# matter more than the "flag set" ones.
#
# Source-level assertions are used for the workflow guard for the same reason
# test_generation_research_grounding.py uses them: exercising `_ground_source_step`
# needs the DBOS runtime plus a live provider. Comments are stripped before matching,
# because a comment DOCUMENTING a pattern reads identically to the pattern itself.

import inspect

from sqlalchemy import inspect as sa_inspect

from app.domains.curriculum.api import admin as admin_api
from app.domains.curriculum.models.content import ContentItem
from app.domains.curriculum.workflows import generation_workflow as gw


def code_only(text: str) -> str:
    return "\n".join(
        line for line in text.splitlines() if not line.lstrip().startswith("#")
    )


ADMIN_SRC = inspect.getsource(admin_api)
GW_SRC = inspect.getsource(gw)
GROUND_STEP = GW_SRC.split("def _ground_source_step")[1].split("\n@DBOS")[0]
GROUND_STEP_CODE = code_only(GROUND_STEP)


# ══════════════════════════════════════════════════════════════════════════════
# 2.7 — the column keeps NULL and False distinct
# ══════════════════════════════════════════════════════════════════════════════
def test_use_research_column_is_nullable_with_no_default():
    """A `default` or `server_default` here would rewrite every existing lesson into a
    choice no admin made — and on a path with a pack that silently turns research off for
    content already generated with it. Nullable-with-no-default is also what makes
    create_all and the migration produce identical schemas.
    """
    col = sa_inspect(ContentItem).columns["use_research"]
    assert col.nullable is True
    assert col.default is None, "a Python-side default collapses NULL into a choice"
    assert col.server_default is None, "a server_default backfills existing rows"


def test_migration_alters_and_never_creates_a_table():
    """content_items is an EXISTING table. An `op.create_table` here would die with
    DuplicateTable after create_all won the CD race — the 2026-07-19 failure mode.
    """
    from pathlib import Path
    # gw.__file__ is backend/app/domains/curriculum/workflows/generation_workflow.py.
    backend_root = Path(gw.__file__).resolve().parents[4]
    mig = backend_root / "migrations" / "versions"
    src = (mig / "a3f9c2e7b514_content_items_use_research.py").read_text(encoding="utf-8")
    # Scoped to upgrade()'s body: the module docstring explains at length WHY there is no
    # server_default, and prose describing the trap reads identically to the trap itself.
    body = code_only(src.split("def upgrade()")[1].split("def downgrade()")[0])
    assert "op.add_column(" in body
    assert "op.create_table(" not in body
    assert "server_default" not in body, "the migration must not backfill existing rows"
    # Guarded, so a re-run or a create_all-first database converges instead of crashing.
    assert "_has_column(" in body


# ══════════════════════════════════════════════════════════════════════════════
# 2.1 / 2.2 / 2.3 — the workflow guard reads the stored choice exactly
# ══════════════════════════════════════════════════════════════════════════════
def test_guard_matches_false_identically_not_truthily():
    """`is False` and not `not lesson.use_research`. The falsy form would treat NULL —
    every lesson that predates this column — as an opt-out, which is precisely the
    platform-wide regression this design exists to avoid.
    """
    assert "lesson.use_research is False" in GROUND_STEP_CODE
    assert "not lesson.use_research" not in GROUND_STEP_CODE


def test_pack_resolution_is_gated_on_both_conditions():
    """RESEARCH_ENABLED *and* not opted out. Dropping either half changes who gets
    research."""
    assert "if platform.active and not opted_out:" in GROUND_STEP_CODE
    assert GROUND_STEP_CODE.count("_usable_research_pack(") == 1, (
        "pack resolution must stay a single guarded call site"
    )


def test_opt_out_reuses_the_existing_disabled_branch():
    """An opted-out lesson must land on the SAME `enabled: False` context an unresearched
    path already produces — not a second ungrounded code path that drifts from it.
    """
    assert GROUND_STEP_CODE.count('"enabled": False') == 1
    assert GROUND_STEP_CODE.count('"enabled": True') == 1


# ══════════════════════════════════════════════════════════════════════════════
# 2.4 / 2.5 / 2.6 — persistence: absent must not erase a stored choice
# ══════════════════════════════════════════════════════════════════════════════
def test_persist_helper_ignores_an_absent_choice():
    """The `is None` early return IS the contract. Without it, every unflagged regenerate
    would write NULL over the admin's stored choice — the same bug as a False default,
    deferred by one request.
    """
    helper = ADMIN_SRC.split("def _persist_research_choice")[1].split("\n@router")[0]
    body = code_only(helper)
    assert "if use_research is None:" in body
    assert body.index("if use_research is None:") < body.index("item.use_research = use_research")


def test_both_endpoints_accept_the_tristate_and_persist_it():
    for handler in ("def generate_content", "def fill_gaps"):
        sig = ADMIN_SRC.split(handler)[1].split(")")[0]
        assert "use_research: bool | None = None" in sig, (
            f"{handler} must take the tri-state, never `bool = False`"
        )
    for handler in ("def generate_content", "def fill_gaps"):
        body = code_only(ADMIN_SRC.split(handler)[1].split("\n@router")[0])
        assert "_persist_research_choice(db, item, use_research)" in body


def test_choice_is_persisted_before_the_workflow_is_enqueued():
    """The workflow reads `use_research` off the lesson row, so persisting after enqueue
    would race the run's first step and the flag would apply a run late."""
    body = code_only(ADMIN_SRC.split("def generate_content")[1].split("\n@router")[0])
    assert body.index("_persist_research_choice(") < body.index("enqueue_lesson_generation(")


# ══════════════════════════════════════════════════════════════════════════════
# Known limitation — asserted so it cannot be mistaken for working
# ══════════════════════════════════════════════════════════════════════════════
def test_fill_gaps_does_not_consult_research_at_all():
    """Fill-gaps grounds only through `_build_source()` and has never read a pack, so it
    honours the opt-out vacuously. Asserted rather than assumed: if someone wires research
    into fill-gaps (tracked as `research-grounding-in-fill-gaps`), this test fails and
    forces the opt-out to be threaded there deliberately instead of by accident.
    """
    fill = GW_SRC.split("def _fill_gaps_plan_step")[1]
    assert "research" not in code_only(fill).lower(), (
        "fill-gaps now touches research — thread the opt-out through it and update "
        "the content-generation delta spec, which currently documents this limitation"
    )
