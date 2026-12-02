# Praxis924 — tests for research-grounded generation (Group 5).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The contract this file exists to defend: **research is an enhancement, never a
# dependency.** Every path that could go wrong — no pack, disabled pack, half-built pack,
# retrieval error — must land on the grounding path the pipeline has always used, and the
# lesson must still generate.
#
# Source-level assertions are used where the property IS a source property: a call site
# that must not move (the draft-first branch) cannot be proven by running one function,
# and the alternative — a full workflow run — needs the DBOS runtime plus a live LLM.
# Comments are stripped before matching, because a comment DOCUMENTING an old pattern
# reads identically to the pattern itself.

import inspect

from app.domains.curriculum.workflows import generation_workflow as gw
from app.domains.curriculum.services.content_generation import MAX_IMPROVE_ROUNDS, MAX_SOURCE_CHARS, SCORE_THRESHOLD, SECTION_PLAN


def code_only(text: str) -> str:
    return "\n".join(
        line for line in text.splitlines() if not line.lstrip().startswith("#")
    )


SRC = inspect.getsource(gw)
WORKFLOW = SRC.split("def generate_lesson_workflow")[1].split("# ======================== Fill-gaps")[0]
WORKFLOW_CODE = code_only(WORKFLOW)


# ══════════════════════════════════════════════════════════════════════════════
# 1. The published-lesson draft path is untouched
# ══════════════════════════════════════════════════════════════════════════════
def test_draft_first_branch_survives_the_per_consumer_rewiring():
    """Owner rule, 2026-08-06: "AI can never overwrite published work."

    Group 5 rewires the loops that sit directly above the persistence steps, which makes
    this the highest-consequence regression available in the whole change — it would
    destroy authored work rather than degrade generated work.

    Asserted per STEP rather than as a total count. The count was `== 2` and G7 (2026-08-13) added
    the branch to the two citation steps as well, so the count fired on a change that *strengthened*
    the very property this test guards — a bare total cannot tell "the branch was deleted" from "the
    branch spread". Naming the steps can.
    """
    for step in ("_persist_sections_step", "_persist_exercises_step",
                 "_append_citations_step", "_ground_source_step"):
        body = SRC.split(f"def {step}")[1].split("\n@DBOS.step()")[0]
        assert "lesson_is_published(db, lid)" in body, (
            f"{step} no longer honours draft-first — a published lesson's live content "
            f"(or its learner-facing Sources list) can be overwritten by generation"
        )
    assert SRC.count("save_draft(") >= 4
    assert SRC.count("snapshot_lesson(") >= 3


def test_sections_step_still_returns_before_deleting_for_a_published_lesson():
    persist = SRC.split("def _persist_sections_step")[1].split("\ndef ")[0]
    after_draft = persist.split("save_draft(")[1]
    assert "return" in after_draft[:150], "the early return that protects live sections is gone"


# ══════════════════════════════════════════════════════════════════════════════
# 2 & 3. Fail open — research absent, disabled, half-built, or broken
# ══════════════════════════════════════════════════════════════════════════════
def test_research_context_defaults_to_disabled():
    """Read with `.get` and a default so a run CHECKPOINTED BEFORE this change resumes
    instead of dying on a KeyError mid-generation."""
    assert 'research = ctx.get("research") or {"enabled": False}' in WORKFLOW
    assert 'ctx["research"]' not in WORKFLOW_CODE


def test_both_consumers_default_to_the_lesson_source():
    assert "section_source = source" in WORKFLOW
    assert "slot_source = source" in WORKFLOW
    assert WORKFLOW.count('if research.get("enabled")') == 2


def test_an_empty_research_source_falls_back():
    """Retrieval returning nothing is not an error — the consumer uses the lesson source."""
    assert WORKFLOW.count('if got["source"]:') == 2


def test_retrieval_degrades_instead_of_raising():
    retr = SRC.split("def _retrieve_evidence_step")[1].split("def _append_citations_step")[0]
    assert "except Exception" in retr
    assert 'return {"source": "", "citations": []}' in retr


def test_only_ready_enabled_packs_are_used():
    pack = SRC.split("def _usable_research_pack")[1].split("# Evidence bias")[0]
    assert "is_disabled.is_(False)" in pack
    assert "DataSourceStatus.ready" in pack
    # Stale is ordered, not filtered: outdated evidence still beats a 200-char seed.
    assert "is_stale.asc()" in pack


# ══════════════════════════════════════════════════════════════════════════════
# 4. The per-prompt budget is unchanged
# ══════════════════════════════════════════════════════════════════════════════
def test_per_consumer_source_is_capped_at_the_same_ceiling():
    assert "MAX_SOURCE_CHARS" in SRC
    assert MAX_SOURCE_CHARS == 3000, "raising this breaks provider tokens-per-minute limits"


# ══════════════════════════════════════════════════════════════════════════════
# 5. Per-consumer retrieval actually uses the consumer's own intent
# ══════════════════════════════════════════════════════════════════════════════
def test_each_slot_retrieves_for_its_own_objective():
    block = WORKFLOW.split("for slot in exercise_slots:")[1].split("slot_results.append")[0]
    assert 'objective = slot.get("objective", "")' in block
    assert "source=slot_source" in block


def test_sections_bias_evidence_by_their_role():
    assert "_SECTION_EVIDENCE_BIAS.get(label" in WORKFLOW
    assert gw._SECTION_EVIDENCE_BIAS["Practical Example"] == ("code", "example")


def test_the_improve_pass_sees_the_same_evidence_as_the_draft():
    """Handing the improve pass the lesson-level source would ask the model to fix a
    section against material it never read."""
    assert "_improve_section_step(label, content, section_source" in WORKFLOW


# ══════════════════════════════════════════════════════════════════════════════
# 6. Exercise identity and the generation contract are unchanged
# ══════════════════════════════════════════════════════════════════════════════
def test_exercise_identity_contract_is_untouched():
    assert "target_count=10" in SRC
    upsert = SRC.split("def _upsert_slot_exercise")[1].split("\ndef ")[0]
    assert "Exercise.slot_key == slot[" in upsert
    assert ".delete()" not in code_only(upsert), "exercise persistence must never delete"


def test_section_plan_and_review_loop_are_unchanged():
    assert len(SECTION_PLAN) == 4
    assert SCORE_THRESHOLD == 7
    assert MAX_IMPROVE_ROUNDS == 2


# ══════════════════════════════════════════════════════════════════════════════
# Citations record the union, and preserve score semantics
# ══════════════════════════════════════════════════════════════════════════════
def test_citation_union_is_appended_on_both_exit_paths():
    """`sections_only` runs stop early; without the append there they would record only
    the lesson-level retrieval."""
    assert WORKFLOW.count("_append_citations_step(content_id, run_id, used_citations)") == 2


def test_citations_append_and_deduplicate_rather_than_replace():
    cit = code_only(SRC.split("def _append_citations_step")[1].split("\ndef ")[0])
    assert "db.add(LessonCitation(" in cit
    assert ".delete(" not in cit
    assert "chunk_id" in cit


def test_raw_score_and_composite_rank_are_both_recorded():
    """`score` keeps meaning raw cosine; the blend goes in its own column."""
    assert "composite_rank=item.get" in SRC
    assert "composite_rank=cit.get" in SRC
