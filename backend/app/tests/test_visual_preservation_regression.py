# Praxis924 — regression test: research/standard regeneration must not delete hand-authored
# `visual:` teaching blocks from a lesson's sections, AND must not detach them from the concept
# they were authored to illustrate.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Two regressions on the same real lesson ("How ChatGPT Actually Thinks"), found the same day:
#   1. (2026-08-25, first pass) its `flow` visual (question -> tokens -> predict next token ->
#      answer) and a context-window visual vanished entirely after Research & Generate — fences
#      live only inside `LessonSection.content` (no separate schema field, see docs/backlog.md's
#      LVS item), the generator never emits that syntax, and `_persist_sections_step`
#      unconditionally overwrote `content`.
#   2. (2026-08-25, same day, found on manual preview of the fix) blocks survived but all landed
#      appended after the whole regenerated section — present on the page, but no longer next to
#      the concept they explain. Both are fixed deterministically in
#      `services/visual_preservation.py` — never by asking the LLM to reproduce or place a fence.

import pytest

from app.tests._factory import core_domain

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Framework, GenerationStatus, LessonLevel, LessonSection, SectionType, Technology
from app.domains.curriculum.workflows import generation_workflow
from app.domains.curriculum.services.visual_preservation import extract_visual_blocks, preserve_visuals

FLOW_VISUAL = (
    "```visual:flow\n"
    "Your question|Tokens|Predict the next token|Answer\n"
    "```"
)
REVEAL_VISUAL = (
    "```visual:reveal\n"
    "Context window|What the model can actually see at once\n"
    "```"
)
COMPARE_VISUAL = (
    "```visual:compare\n"
    "Where did that answer come from|Retrieved evidence vs. the model's own weights\n"
    "```"
)


# ============================== pure function: extract / preserve ==============================

def test_extract_visual_blocks_finds_every_fence_unchanged():
    content = f"Some prose.\n\n{FLOW_VISUAL}\n\nMore prose.\n\n{REVEAL_VISUAL}\n"
    blocks = extract_visual_blocks(content)
    assert blocks == [FLOW_VISUAL, REVEAL_VISUAL]  # byte-for-byte, same order


def test_extract_visual_blocks_on_plain_prose_is_empty():
    assert extract_visual_blocks("Just prose, no fences here.") == []
    assert extract_visual_blocks(None) == []
    assert extract_visual_blocks("") == []


def test_preserve_visuals_appends_old_blocks_onto_new_prose():
    old = f"Old intro.\n\n{FLOW_VISUAL}\n\nOld outro.\n\n{REVEAL_VISUAL}\n"
    new = "Completely rewritten, improved prose with no visuals at all."
    merged = preserve_visuals(new, old)
    assert new in merged
    assert FLOW_VISUAL in merged
    assert REVEAL_VISUAL in merged
    # Type + payload unchanged: the fence text itself is untouched, not paraphrased.
    assert merged.count(FLOW_VISUAL) == 1
    assert merged.count(REVEAL_VISUAL) == 1


def test_preserve_visuals_does_not_duplicate_a_block_the_new_content_already_has():
    old = f"Old prose.\n\n{FLOW_VISUAL}\n"
    new = f"New prose that happens to already include it.\n\n{FLOW_VISUAL}\n"
    merged = preserve_visuals(new, old)
    assert merged.count(FLOW_VISUAL) == 1


def test_preserve_visuals_is_a_no_op_when_old_content_has_no_visuals():
    assert preserve_visuals("new prose", "old prose, no visuals") == "new prose"
    assert preserve_visuals("new prose", None) == "new prose"


# ============================== workflow-level regression pin ==============================

def _lesson_with_visual_sections(db, *, published=False):
    sfx = ContentItem  # placeholder to keep import used; real uniqueness below
    import uuid
    tag = uuid.uuid4().hex[:8]
    tech = Technology(name="VisualPresT", slug=f"visual-pres-tech-{tag}")
    db.add(tech)
    db.commit()
    fw = Framework(domain_id=core_domain(db, tech).id, name="VisualPresFW", slug=f"visual-pres-fw-{tag}")
    db.add(fw)
    db.commit()
    lesson = ContentItem(
        framework_id=fw.id, title="How ChatGPT Actually Thinks", slug=f"visual-pres-{tag}",
        topic="LLMs", level=LessonLevel.basic, order_index=0, content_format="text",
        status=(ContentStatus.published if published else ContentStatus.draft),
        generation_status=GenerationStatus.generated,
    )
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    db.add(LessonSection(
        lesson_id=lesson.id, section_type=SectionType.main_explanation, order_index=0,
        content=f"The mystery.\n\n{FLOW_VISUAL}\n\nSome existing prose worth keeping the gist of.",
        score=8, rounds=0,
    ))
    db.add(LessonSection(
        lesson_id=lesson.id, section_type=SectionType.practical_explanation, order_index=1,
        content=f"Working memory.\n\n{REVEAL_VISUAL}\n\nMore existing prose.",
        score=8, rounds=0,
    ))
    db.commit()
    return lesson


def _regenerated_sections():
    """What a fresh AI generation run hands to `_persist_sections_step` — brand-new prose,
    zero visual syntax, exactly like the real LLM output that exposed this bug."""
    return [
        {
            "section_type": "main_explanation", "content": "Freshly regenerated explanation prose.",
            "score": 9, "rounds": 1, "order_index": 0,
        },
        {
            "section_type": "practical_explanation", "content": "Freshly regenerated practical prose.",
            "score": 9, "rounds": 1, "order_index": 1,
        },
    ]


@pytest.fixture
def workflow_db(db_session, monkeypatch):
    """Route the step's own SessionLocal() at the test session (same pattern as
    test_lesson_review.py's `workflow_db`) — close()/rollback() neutered since the fixture
    session is savepoint-bound to one outer test transaction."""
    monkeypatch.setattr(db_session, "close", lambda: None)
    monkeypatch.setattr(db_session, "rollback", lambda: None)
    monkeypatch.setattr(generation_workflow, "SessionLocal", lambda: db_session)
    return db_session


def test_regenerating_an_unpublished_lesson_preserves_existing_visuals(workflow_db):
    lesson = _lesson_with_visual_sections(workflow_db, published=False)

    generation_workflow._persist_sections_step(str(lesson.id), _regenerated_sections())

    sections = {
        s.section_type: s for s in
        workflow_db.query(LessonSection).filter(LessonSection.lesson_id == lesson.id).all()
    }
    main = sections[SectionType.main_explanation].content
    practical = sections[SectionType.practical_explanation].content

    # New prose is present (regeneration is allowed to change prose)...
    assert "Freshly regenerated explanation prose." in main
    assert "Freshly regenerated practical prose." in practical
    # ...but the exact pre-existing visual block, same kind, same payload, survived unchanged.
    assert extract_visual_blocks(main) == [FLOW_VISUAL]
    assert extract_visual_blocks(practical) == [REVEAL_VISUAL]


def test_research_generate_on_a_published_lesson_preserves_visuals_in_the_new_draft(workflow_db):
    """Published lessons go through save_draft (draft-first), not a live overwrite — the fix
    must apply there too, since the draft is what Preview-as-learner and eventual Publish see."""
    lesson = _lesson_with_visual_sections(workflow_db, published=True)

    generation_workflow._persist_sections_step(str(lesson.id), _regenerated_sections())

    from app.domains.curriculum.models.content import LessonRevision
    draft = (
        workflow_db.query(LessonRevision)
        .filter(LessonRevision.lesson_id == lesson.id, LessonRevision.is_draft.is_(True))
        .first()
    )
    assert draft is not None
    draft_sections = {s["section_type"]: s["content"] for s in draft.sections}
    assert extract_visual_blocks(draft_sections["main_explanation"]) == [FLOW_VISUAL]
    assert extract_visual_blocks(draft_sections["practical_explanation"]) == [REVEAL_VISUAL]
    # The LIVE sections (what learners see today) are completely untouched, still with their
    # original visuals — draft-first means nothing here should have moved.
    live = {
        s.section_type: s.content for s in
        workflow_db.query(LessonSection).filter(LessonSection.lesson_id == lesson.id).all()
    }
    assert extract_visual_blocks(live[SectionType.main_explanation]) == [FLOW_VISUAL]


# ============================== semantic placement (2nd regression) ==============================
# Preservation alone isn't enough — a visual detached from its concept and dumped at the end of
# the section is "present" but not "teaching". These pin that each visual lands back next to the
# regenerated explanation of the SAME concept, using headings as the deterministic anchor.

OLD_SECTION_WITH_THREE_ANCHORED_VISUALS = f"""## Next-token prediction

Explanation of how next-token prediction works, step by step.

{FLOW_VISUAL}

Notice how each step feeds the next one.

## Context window

Explanation of what the context window actually is.

{REVEAL_VISUAL}

If the conversation grows past this window, older turns fall out of view.

## Where did that answer come from

Explanation of grounding versus the model's own trained weights.

{COMPARE_VISUAL}

This distinction matters when you're deciding how much to trust an answer.
"""

NEW_SECTION_SAME_HEADINGS_NO_VISUALS = """## Next-token prediction

A rewritten, research-improved explanation of how the model predicts the next token.

## Context window

A rewritten, research-improved explanation of the context window and working memory.

## Where did that answer come from

A rewritten, research-improved explanation of grounding versus the model's trained weights.
"""


def _heading_start(content: str, heading: str) -> int:
    idx = content.find(f"## {heading}")
    assert idx != -1, f"heading {heading!r} not found in regenerated content"
    return idx


def test_preserve_visuals_reattaches_each_block_to_its_matching_heading_not_the_end():
    merged = preserve_visuals(NEW_SECTION_SAME_HEADINGS_NO_VISUALS, OLD_SECTION_WITH_THREE_ANCHORED_VISUALS)

    # All three survive, unchanged (the first regression, still covered here too).
    assert extract_visual_blocks(merged) == [FLOW_VISUAL, REVEAL_VISUAL, COMPARE_VISUAL]

    next_token_start = _heading_start(merged, "Next-token prediction")
    context_window_start = _heading_start(merged, "Context window")
    grounding_start = _heading_start(merged, "Where did that answer come from")
    flow_pos = merged.index(FLOW_VISUAL)
    reveal_pos = merged.index(REVEAL_VISUAL)
    compare_pos = merged.index(COMPARE_VISUAL)

    # Each visual sits WITHIN its own heading's segment, not after every heading (i.e. not
    # dumped at the end) — this is the exact "several visuals, then more prose" bug found on
    # manual preview.
    assert next_token_start < flow_pos < context_window_start
    assert context_window_start < reveal_pos < grounding_start
    assert grounding_start < compare_pos


def test_preserve_visuals_falls_back_to_append_when_the_concept_truly_disappeared():
    """A heading that no longer exists anywhere in the regenerated content (the concept was
    dropped, not just reworded) has nothing safe to anchor to — the visual must still survive,
    just via the old safety-net behaviour, never silently discarded."""
    old = f"## A concept that gets cut\n\nSome explanation.\n\n{FLOW_VISUAL}\n"
    new = "## An entirely unrelated heading about something else\n\nCompletely different topic.\n"
    merged = preserve_visuals(new, old)
    assert extract_visual_blocks(merged) == [FLOW_VISUAL]
    # Fallback = appended after everything, same as the pre-anchoring behaviour.
    assert merged.index(FLOW_VISUAL) > merged.index("An entirely unrelated heading")


def test_regenerating_with_headings_anchors_visuals_to_the_matching_concept_end_to_end(workflow_db):
    """Workflow-level pin: the same three-visual, three-heading lesson through the real
    `_persist_sections_step` path, not just the pure function."""
    lesson = _lesson_with_visual_sections(workflow_db, published=False)
    # Overwrite the fixture's plain (headingless) sections with the heading-anchored ones for
    # this test, so the workflow step reads THIS lesson's real prior content.
    (
        workflow_db.query(LessonSection)
        .filter(LessonSection.lesson_id == lesson.id, LessonSection.section_type == SectionType.main_explanation)
        .update({"content": OLD_SECTION_WITH_THREE_ANCHORED_VISUALS})
    )
    workflow_db.commit()

    generation_workflow._persist_sections_step(str(lesson.id), [
        {
            "section_type": "main_explanation", "content": NEW_SECTION_SAME_HEADINGS_NO_VISUALS,
            "score": 9, "rounds": 1, "order_index": 0,
        },
        {
            "section_type": "practical_explanation", "content": "Freshly regenerated practical prose.",
            "score": 9, "rounds": 1, "order_index": 1,
        },
    ])

    main = (
        workflow_db.query(LessonSection)
        .filter(LessonSection.lesson_id == lesson.id, LessonSection.section_type == SectionType.main_explanation)
        .first()
    ).content

    assert extract_visual_blocks(main) == [FLOW_VISUAL, REVEAL_VISUAL, COMPARE_VISUAL]
    assert (
        _heading_start(main, "Next-token prediction") < main.index(FLOW_VISUAL) < _heading_start(main, "Context window")
    )
    assert (
        _heading_start(main, "Context window") < main.index(REVEAL_VISUAL)
        < _heading_start(main, "Where did that answer come from")
    )


# ---------------------------------------------------------------------------
# WIRING GUARD (added 2026-08-25, second pass).
#
# The original fix covered only the GENERATE path (`_persist_sections_step`),
# leaving three other paths that overwrite `LessonSection.content` from an LLM
# rewrite containing no `visual:` fences — each a silent way to delete
# hand-authored teaching visuals:
#   1. content_generation.revise_section_content        (admin revise, persists)
#   2. content_generation.preview_section_revision      (the diff Accept writes)
#   3. generation_workflow._persist_revised_section_step (whole-lesson revise)
#
# Testing `preserve_visuals()` again here would be tautological — it is already
# covered above. What actually regressed was the WIRING, so that is what this
# guards: every site that assigns generated/revised prose into a section must
# route it through preserve_visuals first. Source-level, in the same spirit as
# test_llm_runnable.py / test_research_control_single_reader.py, so a NEW
# overwrite path added later fails the build instead of silently reopening this.
# ---------------------------------------------------------------------------
import ast
import pathlib


def _assignments_into_section_content(path: pathlib.Path) -> list:
    """Return source lines assigning to `section.content` / `s["content"]`."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    hits = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        for tgt in node.targets:
            is_attr = isinstance(tgt, ast.Attribute) and tgt.attr == "content"
            is_sub = (isinstance(tgt, ast.Subscript)
                      and isinstance(tgt.slice, ast.Constant) and tgt.slice.value == "content")
            if is_attr or is_sub:
                hits.append((node.lineno, ast.unparse(node)))
    return hits


def test_every_section_content_overwrite_routes_through_preserve_visuals():
    root = pathlib.Path(__file__).resolve().parents[1]
    targets = [
        root / "domains" / "curriculum" / "services" / "content_generation.py",
        root / "domains" / "curriculum" / "workflows" / "generation_workflow.py",
    ]
    unguarded = []
    for path in targets:
        src = path.read_text(encoding="utf-8").splitlines()
        for lineno, stmt in _assignments_into_section_content(path):
            # Guarded either inline (`= preserve_visuals(...)`) or on the line
            # immediately above (`content = preserve_visuals(content, ...)`).
            window = " ".join(src[max(0, lineno - 6):lineno])
            if "preserve_visuals" not in stmt and "preserve_visuals" not in window:
                unguarded.append(f"{path.name}:{lineno}  {stmt}")
    assert not unguarded, (
        "These write section content without preserving hand-authored `visual:` blocks "
        "(2026-08-25 regression). Route each through preserve_visuals(): "
        + "; ".join(unguarded)
    )


# ---------------------------------------------------------------------------
# TEACHING CONNECTION (2026-08-26)
#
# preserve_visuals() fixed WHERE a visual lands; it could not fix the prose around
# it. The generator had no idea visuals existed, so a regenerated section neither
# introduced nor interpreted the diagram spliced into it. These pin the contract
# that closes that gap — and, critically, that it stays INERT for sections with no
# visuals.
# ---------------------------------------------------------------------------
from app.integrations.ai.llm_service import _visual_block
from app.domains.curriculum.services.visual_preservation import describe_visuals, preserve_visuals

_VIS = "```visual:compare\n# Same model. Same English. Different outcome.\n[ok] a\n---\n[no] b\n```"
_AUTHORED = (
    "### The Mystery\n\nWatch two attempts:\n\n" + _VIS + "\n\nNo translation. It just chatted.\n"
)


def test_describe_visuals_is_metadata_only_never_the_payload():
    """The block body is authoritative and must never travel as prompt content —
    only kind + anchor + a short gist do."""
    [meta] = describe_visuals(_AUTHORED)
    assert meta["kind"] == "compare"
    assert meta["anchor"] == "The Mystery"
    assert meta["gist"] == "Same model. Same English. Different outcome."
    # the actual spec lines are NOT carried
    assert "[ok] a" not in str(meta)
    assert "```" not in str(meta)


def test_prompt_block_is_empty_without_visuals():
    """A section with no visuals must produce a byte-identical prompt to before this
    feature existed — the whole reason the block is conditional."""
    assert _visual_block(None) == ""
    assert _visual_block([]) == ""
    assert _visual_block(describe_visuals("## Just prose\n\nNo visuals here.")) == ""


def test_prompt_block_instructs_lead_in_and_interpretation_but_forbids_authoring():
    block = _visual_block(describe_visuals(_AUTHORED))
    assert "compare" in block and "The Mystery" in block      # which visual, which concept
    assert "before" in block.lower() and "after" in block.lower()   # lead-in + lead-out
    # must never invite the model to author/move a visual — placement stays deterministic
    assert "Do NOT write the visual yourself" in block
    assert "do NOT move one" in block


def test_round_trip_prose_references_visual_and_block_survives_byte_for_byte():
    """End-to-end shape: model writes prose that sets up + interprets the visual (it
    never emits the fence), then preserve_visuals splices the ORIGINAL block back."""
    model_output = (
        "### The Mystery\n\nWatch what happens with two attempts:\n\n"
        "Notice the second one never translated at all — it just chatted.\n"
    )
    assert "```visual:" not in model_output          # model must not author the block
    result = preserve_visuals(model_output, _AUTHORED)
    assert _VIS in result                             # byte-for-byte survival
    idx = result.index(_VIS)
    assert "Watch what happens" in result[:idx]       # set-up precedes it
    assert "Notice the second one" in result[idx:]    # interpretation follows it
