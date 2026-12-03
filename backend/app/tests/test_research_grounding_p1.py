# Praxis924 — P1/P2: research generation evidence assembly + ranking (2.2, 2.6, 2.7, 2.3).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# All pure-function / DB-light tests — no LLM call, no Tavily/Jina, no live stack needed.

import uuid

from app.domains.curriculum.workflows.generation_workflow import MAX_SOURCE_CHARS, _assemble_evidence
from app.integrations.ai.llm_service import LLMService
from app.domains.curriculum.services.source_registry import composite_rank


# ── 2.2: evidence assembly — typed, capped, never truncates mid-block ──────────────────────

def test_units_render_with_type_labels():
    units = [
        {"type": "code", "text": "print('hi')"},
        {"type": "warning", "text": "Do not do this in production."},
        {"type": "", "text": "Plain untyped text (an admin upload chunk)."},
    ]
    out = _assemble_evidence(units)
    assert "[CODE]\nprint('hi')" in out
    assert "[WARNING]\nDo not do this in production." in out
    assert "Plain untyped text (an admin upload chunk)." in out
    assert "[]" not in out  # untyped units must render unlabelled, not with an empty label


def test_evidence_is_capped_and_never_truncates_a_unit_mid_block():
    """Units are dropped WHOLE past the cap — never truncated mid-block, which would hand the
    model half a code sample it then completes from memory (the documented failure mode)."""
    big_unit_text = "A" * (MAX_SOURCE_CHARS - 100)
    units = [
        {"type": "code", "text": big_unit_text},
        {"type": "example", "text": "B" * 500},  # must be dropped whole, not half-included
    ]
    out = _assemble_evidence(units)
    assert len(out) <= MAX_SOURCE_CHARS
    assert "[EXAMPLE]" not in out, "a unit that doesn't fit must be dropped whole, not truncated in"
    assert out.count("A") == len(big_unit_text), "the unit that DOES fit must render complete, untruncated"


def test_empty_units_list_renders_empty_source():
    assert _assemble_evidence([]) == ""


def test_units_with_blank_text_are_skipped():
    units = [{"type": "code", "text": "   "}, {"type": "fact", "text": "Real content."}]
    out = _assemble_evidence(units)
    assert "Real content." in out
    assert out.count("\n\n") == 0  # no leading separator from the skipped blank unit


# ── 2.6: conflicting sources ranked deterministically (trust tier alone) ───────────────────

def test_composite_rank_is_pure_and_deterministic():
    kwargs = dict(
        semantic=0.6, trust_tier=80, chunk_version="1.0", requested_version="1.0",
        objective="routing", topic="FastAPI", skill="routing", concept="decorators",
        is_stale=False,
    )
    assert composite_rank(**kwargs) == composite_rank(**kwargs) == composite_rank(**kwargs)


def test_composite_rank_orders_by_trust_tier_when_semantic_score_ties():
    low_trust = composite_rank(semantic=0.5, trust_tier=10)
    high_trust = composite_rank(semantic=0.5, trust_tier=90)
    assert high_trust > low_trust, "higher trust tier must rank above lower, all else equal"


def test_composite_rank_rewards_a_matching_pinned_version():
    matched = composite_rank(semantic=0.5, trust_tier=50, chunk_version="2.0", requested_version="2.0")
    mismatched = composite_rank(semantic=0.5, trust_tier=50, chunk_version="1.0", requested_version="2.0")
    assert matched > mismatched


def test_composite_rank_penalizes_staleness():
    fresh = composite_rank(semantic=0.5, trust_tier=50, is_stale=False)
    stale = composite_rank(semantic=0.5, trust_tier=50, is_stale=True)
    assert fresh > stale


def test_composite_rank_treats_no_trust_tier_as_official_docs_not_zero():
    """An admin upload has no trust_tier at all. It must NOT be pushed below a low-trust
    scraped page just because the scraper happens to record a tier and the upload doesn't."""
    upload_like = composite_rank(semantic=0.5, trust_tier=None)
    low_trust_scrape = composite_rank(semantic=0.5, trust_tier=10)
    assert upload_like > low_trust_scrape


# ── 2.7: score (raw cosine) vs composite_rank (blended) are never conflated ────────────────

def test_rerank_leaves_raw_score_untouched_while_setting_composite_rank():
    from app.domains.curriculum.services.datasource_service import _rerank
    from app.domains.curriculum.models.content import ContentChunk

    # Equal semantic scores, so trust tier is what decides the order — W_TRUST=0.30 is a
    # bounded tie-breaking nudge (max spread 0.3 across the whole 0-100 tier range), not an
    # override of semantic relevance, so a large semantic gap must NOT be used here or the
    # trust-tier effect being tested would be swamped (found by this test's first draft).
    chunk_hi = ContentChunk(
        id=uuid.uuid4(), data_source_id=uuid.uuid4(), framework_id=uuid.uuid4(),
        text="x", order_index=0, trust_tier=90,
    )
    chunk_lo = ContentChunk(
        id=uuid.uuid4(), data_source_id=uuid.uuid4(), framework_id=uuid.uuid4(),
        text="y", order_index=1, trust_tier=10,
    )
    items = [
        {"chunk": chunk_lo, "score": 0.6, "method": "vector"},
        {"chunk": chunk_hi, "score": 0.6, "method": "vector"},
    ]
    out = _rerank(items, stale_ids=set(), requested_version=None, objective=None)

    for item in out:
        # `score` is exactly the raw cosine similarity the search produced — reranking must
        # never overwrite it with the blended value.
        assert item["score"] == 0.6
        assert "composite_rank" in item and item["composite_rank"] is not None
        assert item["method"] == "research"  # a trust-tiered chunk is relabelled research

    # Equal cosine score, so the HIGHER-trust chunk ranking first proves composite_rank (not
    # score) drove the ordering.
    assert out[0]["chunk"] is chunk_hi


def test_rerank_is_a_no_op_when_no_candidate_has_a_trust_tier():
    """An admin-upload-only framework has no tiers anywhere — ordering must be completely
    untouched, not merely stable-sorted with equal keys."""
    from app.domains.curriculum.services.datasource_service import _rerank
    from app.domains.curriculum.models.content import ContentChunk

    items = [
        {"chunk": ContentChunk(id=uuid.uuid4(), data_source_id=uuid.uuid4(),
                                framework_id=uuid.uuid4(), text="a", order_index=0), "score": 0.1},
        {"chunk": ContentChunk(id=uuid.uuid4(), data_source_id=uuid.uuid4(),
                                framework_id=uuid.uuid4(), text="b", order_index=1), "score": 0.9},
    ]
    out = _rerank(list(items), stale_ids=set(), requested_version=None, objective=None)
    assert out is items or out == items
    assert "composite_rank" not in out[0]


# ── 2.3 (P2): pinned_version is stated as a consistency constraint, never a claim to assert ─

def test_version_block_never_instructs_the_model_to_state_the_version():
    block = LLMService._version_block("1.2.3")
    assert "1.2.3" in block  # the version IS present, as context
    assert "be consistent with" in block.lower() or "must be consistent" in block.lower()
    assert "mention the version" not in block.lower()
    assert "state the version" not in block.lower()
    assert "do not assert a version number the source does not state" in block.lower()


def test_version_block_is_empty_when_no_pinned_version():
    """Every seed-grounded prompt (24 of 25 Learning Paths) must stay byte-identical to its
    pre-research-work form — an empty block, not a version-shaped placeholder."""
    assert LLMService._version_block(None) == ""
    assert LLMService._version_block("") == ""
    assert LLMService._version_block("   ") == ""
