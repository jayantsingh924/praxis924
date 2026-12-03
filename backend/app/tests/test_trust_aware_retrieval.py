# Praxis924 — tests for trust-aware retrieval ranking (Group 3).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# DB-free by construction: `composite_rank` is a pure function and `_rerank` operates on
# a plain list of dicts, so the ranking policy is testable with lightweight stand-ins for
# chunks. The SQL-level behaviour (disabled-source exclusion, evidence_type filtering) is
# covered by the live-stack integration tests, not here.

import pytest

from app.domains.curriculum.services import source_registry as reg
from app.domains.curriculum.services.datasource_service import _rerank


class FakeChunk:
    """Only the fields `_rerank` reads. A real ContentChunk would drag in the ORM,
    pgvector and a database for a test about arithmetic."""

    def __init__(self, name, *, trust_tier=None, pinned_version=None,
                 topic=None, skill=None, concept=None, data_source_id="ds-1"):
        self.name = name
        self.trust_tier = trust_tier
        self.pinned_version = pinned_version
        self.topic = topic
        self.skill = skill
        self.concept = concept
        self.data_source_id = data_source_id

    def __repr__(self):
        return f"<{self.name}>"


def item(chunk, score, method="vector"):
    return {"chunk": chunk, "score": score, "method": method}


def names(items):
    return [i["chunk"].name for i in items]


# ══════════════════════════════════════════════════════════════════════════════
# THE compatibility contract — the reason Group 3 is safe to merge
# ══════════════════════════════════════════════════════════════════════════════
def test_untiered_chunks_are_returned_completely_untouched():
    """An admin-uploaded dataset has no trust tiers anywhere, so ranking must not run
    at all: A → B → C → D in, A → B → C → D out.

    Asserted as identity, not just equal ordering. `_rerank` returns the SAME list
    object with the SAME dicts and adds no keys — which is a stronger guarantee than
    "the sort happened to be stable", and it is what makes this change mergeable
    without re-validating every existing lesson's grounding.
    """
    a, b, c, d = (FakeChunk(x) for x in "ABCD")
    original = [item(a, 0.9), item(b, 0.8), item(c, 0.7), item(d, 0.6)]
    before = list(original)

    out = _rerank(original, stale_ids=set(), requested_version=None, objective=None)

    assert out is original                      # same list object
    assert out == before                        # same dicts, same order
    assert names(out) == ["A", "B", "C", "D"]
    assert all("composite_rank" not in i for i in out)   # no key added
    assert all(i["method"] == "vector" for i in out)     # method untouched


def test_untiered_ordering_survives_a_deliberately_adversarial_order():
    """Even when the incoming order contradicts the scores, it is preserved — because
    no ranking runs. This is what proves the guard, not the sort."""
    lo, hi = FakeChunk("low-score-first"), FakeChunk("high-score-second")
    out = _rerank([item(lo, 0.1), item(hi, 0.99)],
                  stale_ids=set(), requested_version=None, objective=None)
    assert names(out) == ["low-score-first", "high-score-second"]


def test_raw_score_is_never_overwritten_by_the_composite():
    """`score` means raw cosine, always. The blended value goes in its own key."""
    scraped = FakeChunk("docs", trust_tier=reg.TRUST_TIER_OFFICIAL_DOCS)
    out = _rerank([item(scraped, 0.61)],
                  stale_ids=set(), requested_version=None, objective=None)
    assert out[0]["score"] == 0.61
    assert out[0]["composite_rank"] != 0.61
    assert out[0]["composite_rank"] > 0.61      # trust is additive


# ══════════════════════════════════════════════════════════════════════════════
# Trust weighting
# ══════════════════════════════════════════════════════════════════════════════
def test_higher_trust_beats_a_marginally_closer_semantic_match():
    repo = FakeChunk("repo", trust_tier=reg.TRUST_TIER_OFFICIAL_REPO)
    docs = FakeChunk("docs", trust_tier=reg.TRUST_TIER_OFFICIAL_DOCS)
    # repo is 0.02 closer — inside the ~0.03 trust gap between tier 90 and tier 100.
    out = _rerank([item(repo, 0.72), item(docs, 0.70)],
                  stale_ids=set(), requested_version=None, objective=None)
    assert names(out) == ["docs", "repo"]


def test_a_clearly_better_semantic_match_still_wins():
    """Trust is a thumb on the scale, not an override. If official docs were allowed to
    beat any relevance gap, retrieval would return authoritative-but-irrelevant text."""
    repo = FakeChunk("repo", trust_tier=reg.TRUST_TIER_OFFICIAL_REPO)
    docs = FakeChunk("docs", trust_tier=reg.TRUST_TIER_OFFICIAL_DOCS)
    out = _rerank([item(docs, 0.40), item(repo, 0.85)],
                  stale_ids=set(), requested_version=None, objective=None)
    assert names(out) == ["repo", "docs"]


def test_an_admin_upload_is_not_demoted_below_a_scraped_page():
    """A missing tier means "operator chose this", not "untrusted". An upload that the
    admin curated deliberately must not lose to a scraped doc page at equal similarity."""
    upload = FakeChunk("upload", trust_tier=None)
    scraped = FakeChunk("scraped", trust_tier=reg.TRUST_TIER_OFFICIAL_REPO)
    out = _rerank([item(scraped, 0.70), item(upload, 0.70)],
                  stale_ids=set(), requested_version=None, objective=None)
    assert names(out) == ["upload", "scraped"]


# ══════════════════════════════════════════════════════════════════════════════
# Version, staleness, objective
# ══════════════════════════════════════════════════════════════════════════════
def test_version_match_is_promoted():
    match = FakeChunk("v0.115", trust_tier=90, pinned_version="0.115")
    other = FakeChunk("v0.100", trust_tier=90, pinned_version="0.100")
    out = _rerank([item(other, 0.75), item(match, 0.72)],
                  stale_ids=set(), requested_version="0.115", objective=None)
    assert names(out) == ["v0.115", "v0.100"]


def test_version_is_ignored_when_the_caller_asks_for_none():
    match = FakeChunk("pinned", trust_tier=90, pinned_version="0.115")
    plain = FakeChunk("unpinned", trust_tier=90)
    out = _rerank([item(plain, 0.80), item(match, 0.70)],
                  stale_ids=set(), requested_version=None, objective=None)
    assert names(out) == ["unpinned", "pinned"]


def test_stale_pack_is_down_ranked_but_still_returned():
    """Down-ranked, not excluded: stale evidence still grounds a lesson better than a
    200-character seed does."""
    fresh = FakeChunk("fresh", trust_tier=90, data_source_id="ds-fresh")
    stale = FakeChunk("stale", trust_tier=100, data_source_id="ds-stale")
    out = _rerank([item(stale, 0.80), item(fresh, 0.70)],
                  stale_ids={"ds-stale"}, requested_version=None, objective=None)
    assert names(out) == ["fresh", "stale"]
    assert len(out) == 2


def test_objective_overlap_breaks_a_tie():
    on_topic = FakeChunk("on-topic", trust_tier=90, topic="dependency injection")
    off_topic = FakeChunk("off-topic", trust_tier=90, topic="static files")
    out = _rerank([item(off_topic, 0.70), item(on_topic, 0.70)],
                  stale_ids=set(), requested_version=None,
                  objective="Explain dependency injection in FastAPI")
    assert names(out) == ["on-topic", "off-topic"]


# ══════════════════════════════════════════════════════════════════════════════
# method labelling
# ══════════════════════════════════════════════════════════════════════════════
def test_research_hits_are_labelled_research_and_others_are_not():
    """Without its own method value the existing citation UI would show a trust-ranked
    research hit as a plain vector hit — the wrong provenance for a learner."""
    researched = FakeChunk("researched", trust_tier=100)
    uploaded = FakeChunk("uploaded", trust_tier=None)
    out = _rerank([item(researched, 0.8), item(uploaded, 0.8)],
                  stale_ids=set(), requested_version=None, objective=None)
    by_name = {i["chunk"].name: i for i in out}
    assert by_name["researched"]["method"] == "research"
    assert by_name["uploaded"]["method"] == "vector"


# ══════════════════════════════════════════════════════════════════════════════
# composite_rank as a pure function
# ══════════════════════════════════════════════════════════════════════════════
def test_composite_rank_is_deterministic():
    kw = dict(semantic=0.7, trust_tier=95, chunk_version="1.0",
              requested_version="1.0", objective="caching", topic="caching")
    assert reg.composite_rank(**kw) == reg.composite_rank(**kw)


def test_missing_semantic_uses_a_neutral_midpoint():
    """Keyword and first-N hits carry no similarity. Scoring them 0 would make any
    vector hit win automatically; 1.0 would do the reverse."""
    assert reg.composite_rank(semantic=None, trust_tier=100) == pytest.approx(
        reg.NEUTRAL_SEMANTIC + 1.0 * reg.W_TRUST
    )


def test_weights_are_ordered_by_intended_influence():
    assert reg.W_TRUST > reg.W_VERSION > reg.W_OBJECTIVE


def test_stale_penalty_outweighs_every_advantage_a_stale_chunk_can_gather():
    """The invariant that actually matters: a fresh chunk must beat a stale one at equal
    similarity, no matter what else the stale one has going for it.

    The bound is the maximum *advantage*, not the whole trust term. Trust contributes
    `tier/100 * W_TRUST` to BOTH candidates, so the differential is only the tier gap —
    within Phase 1 that is 100 vs 90, i.e. `W_TRUST * 0.10` = 0.03 — plus a version match
    and an objective match the stale chunk might also win. Total 0.21 against a penalty
    of 0.25.

    (An earlier version of this test asserted `STALE_PENALTY > W_TRUST`, which is both
    false at these weights and the wrong question: it compares a differential against an
    absolute. The ranking was correct; the assertion was not.)
    """
    lowest_phase_1_tier = reg.TRUST_TIER_OFFICIAL_REPO
    max_tier_advantage = reg.W_TRUST * (
        (reg.TRUST_TIER_OFFICIAL_DOCS - lowest_phase_1_tier) / 100.0
    )
    max_advantage = max_tier_advantage + reg.W_VERSION + reg.W_OBJECTIVE
    assert reg.STALE_PENALTY > max_advantage

    # And demonstrated end to end: best-case stale still loses to worst-case fresh.
    stale_best = reg.composite_rank(
        semantic=0.70, trust_tier=reg.TRUST_TIER_OFFICIAL_DOCS,
        chunk_version="1.0", requested_version="1.0",
        objective="caching", topic="caching", is_stale=True,
    )
    fresh_worst = reg.composite_rank(semantic=0.70, trust_tier=lowest_phase_1_tier)
    assert fresh_worst > stale_best
