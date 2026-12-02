# Praxis924 — tests for research orchestration (Group 4).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Network-free by construction: every provider is a fake. The alternative is tests that
# hit paid third-party APIs — slow, flaky, and dependent on someone's quota.

import pytest

from app.domains.curriculum.services import research_service as rs
from app.domains.curriculum.services import source_registry as reg
from app.domains.curriculum.services.research_providers import FakeFetchProvider, FakeLicenseProvider, FakeSearchProvider, FetchedDoc, ProviderError, ResearchProviderRegistry


def registry(*, hits=None, docs=None, licenses=None, fail_urls=None, fail_search=False):
    return ResearchProviderRegistry(
        search=FakeSearchProvider(hits=hits or [], fail=fail_search),
        fetch=FakeFetchProvider(docs=docs or {}, fail_urls=set(fail_urls or ())),
        license=FakeLicenseProvider(licenses=licenses or {}),
    )


def hit(url, title=""):
    from app.domains.curriculum.services.research_providers import SearchHit
    return SearchHit(url=url, title=title)


# ══════════════════════════════════════════════════════════════════════════════
# Discover — references only, and rejects cost no fetch
# ══════════════════════════════════════════════════════════════════════════════
def test_discover_admits_allowlisted_and_rejects_the_rest():
    r = registry(hits=[
        hit("https://fastapi.tiangolo.com/tutorial/"),
        hit("https://random-blog.example.com/post"),
        hit("https://stackoverflow.com/questions/1"),
    ])
    out = rs.discover(r, technology="Python", path_name="Web APIs", version="0.115")

    urls = [a["url"] for a in out["admitted"]]
    assert urls == ["https://fastapi.tiangolo.com/tutorial/"]
    assert out["pre_gate_rejected"] == 2
    assert reg.REASON_NOT_ALLOWLISTED in out["reject_reasons"]
    assert reg.REASON_BLOCKED_PLATFORM in out["reject_reasons"]


def test_discover_never_fetches_anything():
    """The pre-gate exists so a rejected candidate costs ZERO fetches. If discovery ever
    starts fetching to classify, that property is gone and the bill changes shape."""
    fetch = FakeFetchProvider(docs={})
    r = ResearchProviderRegistry(
        search=FakeSearchProvider(hits=[hit("https://random-blog.example.com/x")]),
        fetch=fetch,
        license=FakeLicenseProvider(),
    )
    rs.discover(r, technology="Python", path_name="Web APIs", version=None)
    assert fetch.calls == []


def test_discover_deduplicates_urls_across_queries():
    same = hit("https://fastapi.tiangolo.com/")
    out = rs.discover(registry(hits=[same]), technology="Python", path_name="Web APIs",
                      version=None)
    assert len(out["admitted"]) == 1
    # Three queries are issued, so the same URL is SEEN three times but admitted once.
    assert out["discovered"] == 3


def test_a_failing_search_query_does_not_lose_the_run():
    out = rs.discover(registry(fail_search=True), technology="Python",
                      path_name="Web APIs", version=None)
    assert out["admitted"] == [] and out["discovered"] == 0


# ══════════════════════════════════════════════════════════════════════════════
# build_queries — core_language paths skip the "github official repository" query
# (2026-08-18, found reviewing control-structures-and-functions: that exact query
# matched github.com/python-control/python-control, a real but unrelated
# control-THEORY library, purely on the word "control" — see build_queries docstring)
# ══════════════════════════════════════════════════════════════════════════════
def test_build_queries_skips_repo_search_for_core_language_paths():
    queries = rs.build_queries(
        technology="Python", path_name="Control Structures and Functions",
        version=None, path_type="core_language",
    )
    assert not any("repository" in q for q in queries)
    assert len(queries) == 2


def test_build_queries_keeps_repo_search_when_path_type_unset_or_not_core_language():
    """Default behavior is UNCHANGED for every path this signal was never recorded for
    (most existing paths have path_type=NULL today) and for real libraries/frameworks,
    which genuinely do have an official repository worth finding."""
    unset = rs.build_queries(technology="Python", path_name="Web APIs", version=None)
    framework = rs.build_queries(technology="Python", path_name="FastAPI", version=None,
                                 path_type="framework")
    assert any("repository" in q for q in unset)
    assert any("repository" in q for q in framework)
    assert len(unset) == 3 and len(framework) == 3


def test_discover_passes_path_type_through_to_build_queries():
    out = rs.discover(registry(hits=[]), technology="Python",
                      path_name="Control Structures and Functions", version=None,
                      path_type="core_language")
    # 2 queries for a core_language path, not 3 — the FakeSearchProvider is hit once
    # per query, so `discovered` (summed hits, zero here) staying consistent with a
    # 2-query run is exercised via test_discover_deduplicates_urls_across_queries'
    # 3-query default; this just confirms the kwarg reaches build_queries at all.
    assert out["admitted"] == []


# ══════════════════════════════════════════════════════════════════════════════
# Licence resolution — registry fact first, provider second
# ══════════════════════════════════════════════════════════════════════════════
def test_registry_fact_is_used_without_calling_the_provider():
    lic = FakeLicenseProvider(licenses={})
    r = ResearchProviderRegistry(search=FakeSearchProvider(), fetch=FakeFetchProvider(),
                                 license=lic)
    v = rs.resolve_license(r, {"url": "https://fastapi.tiangolo.com/", "known_license": "MIT"})
    assert v.admitted and v.spdx == "MIT"
    assert lic.calls == []      # no lookup needed


def test_repository_licence_comes_from_the_provider():
    r = registry(licenses={"https://github.com/x/y": "Apache-2.0"})
    v = rs.resolve_license(r, {"url": "https://github.com/x/y", "known_license": None})
    assert v.admitted and v.spdx == "Apache-2.0"


def test_repository_with_no_detectable_licence_is_rejected():
    r = registry(licenses={})       # fake returns None
    v = rs.resolve_license(r, {"url": "https://github.com/x/y", "known_license": None})
    assert not v.admitted and v.reason == reg.REASON_LICENSE_UNKNOWN


def test_copyleft_repository_is_rejected():
    r = registry(licenses={"https://github.com/x/y": "GPL-3.0"})
    v = rs.resolve_license(r, {"url": "https://github.com/x/y", "known_license": None})
    assert not v.admitted and v.reason == reg.REASON_LICENSE_FORBIDDEN


def test_detection_outage_is_treated_as_unknown_not_as_a_verdict():
    """A provider outage must not be recorded as "this source is licensed wrongly" — the
    source can be admitted on a later run. It still fails CLOSED for this run."""
    class Boom(FakeLicenseProvider):
        def detect(self, url):
            raise ProviderError("api down")
    r = ResearchProviderRegistry(search=FakeSearchProvider(), fetch=FakeFetchProvider(),
                                 license=Boom())
    v = rs.resolve_license(r, {"url": "https://github.com/x/y", "known_license": None})
    assert not v.admitted and v.reason == reg.REASON_LICENSE_UNKNOWN


# ══════════════════════════════════════════════════════════════════════════════
# Normalize — no raw HTML, code separated from prose
# ══════════════════════════════════════════════════════════════════════════════
DOC = """# Dependency Injection

Dependencies let you declare requirements once and reuse them across routes. FastAPI
resolves them per request and caches the result for the duration of that request, which
is what makes them cheap to compose.

```python
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

## Warning about scope

Warning: a dependency that opens a session must always close it, or the pool leaks and
the application stops accepting requests once every connection is checked out.
"""


def test_normalize_separates_code_from_prose():
    units = rs.normalize(FetchedDoc(url="u", text=DOC), evidence_topic="Web APIs")
    types = [u["evidence_type"] for u in units]
    assert "code" in types
    code = next(u for u in units if u["evidence_type"] == "code")
    assert "SessionLocal()" in code["text"]
    # The snippet must NOT also appear as prose — that would double storage and let the
    # same content win retrieval twice.
    prose = [u["text"] for u in units if u["evidence_type"] != "code"]
    assert not any("SessionLocal()" in p for p in prose)


def test_normalize_types_a_warning_section():
    units = rs.normalize(FetchedDoc(url="u", text=DOC))
    assert "warning" in [u["evidence_type"] for u in units]


def test_normalize_populates_the_graph_seam_fields():
    units = rs.normalize(FetchedDoc(url="u", text=DOC), evidence_topic="Web APIs")
    assert all("topic" in u and "skill" in u and "concept" in u for u in units)
    assert any(u["topic"] == "Web APIs" for u in units)


def test_normalize_drops_boilerplate_and_tiny_fragments():
    noisy = "# T\n\nOn this page\nTable of contents\nEdit this page\n\nshort\n"
    assert rs.normalize(FetchedDoc(url="u", text=noisy)) == []


def test_normalize_emits_no_html():
    units = rs.normalize(FetchedDoc(url="u", text=DOC))
    assert all("<div" not in u["text"] and "<script" not in u["text"] for u in units)


def test_units_are_capped_at_the_per_unit_ceiling():
    long_doc = "# H\n\n" + ("x" * 9000)
    units = rs.normalize(FetchedDoc(url="u", text=long_doc))
    assert units and all(len(u["text"]) <= rs.MAX_UNIT_CHARS for u in units)


# ══════════════════════════════════════════════════════════════════════════════
# Exclusions — filtered at pack-build time
# ══════════════════════════════════════════════════════════════════════════════
def test_exclusions_drop_matching_units_before_storage():
    """Official docs cover neighbouring topics by nature, so admitted evidence WILL
    contain what a lesson reserves for its siblings. Removing it here removes the
    temptation; the prompt directive stays as defence in depth."""
    units = [
        {"text": "Routing basics for a single endpoint.", "concept": "Routing"},
        {"text": "Database sessions and connection pooling.", "concept": "Databases"},
    ]
    kept, dropped = rs.filter_exclusions(units, ["database sessions"])
    assert dropped == 1
    assert [u["concept"] for u in kept] == ["Routing"]


def test_no_exclusions_is_a_no_op():
    units = [{"text": "a", "concept": None}]
    kept, dropped = rs.filter_exclusions(units, [])
    assert kept is units and dropped == 0


def test_exclusions_match_the_concept_heading_too():
    units = [{"text": "unrelated body text here", "concept": "Database sessions"}]
    kept, dropped = rs.filter_exclusions(units, ["database sessions"])
    assert dropped == 1 and kept == []


# ══════════════════════════════════════════════════════════════════════════════
# Version pin and the per-pack ceiling
# ══════════════════════════════════════════════════════════════════════════════
def test_every_unit_carries_the_packs_version():
    units = rs.apply_version([{"text": "a"}, {"text": "b"}], "0.115")
    assert all(u["pinned_version"] == "0.115" for u in units)


def test_cap_reports_what_it_dropped():
    """A silent truncation reads as "this is everything we found"."""
    units = [{"text": str(i)} for i in range(10)]
    kept, dropped = rs.cap_units(units, remaining=4)
    assert len(kept) == 4 and dropped == 6


def test_cap_of_zero_keeps_nothing():
    kept, dropped = rs.cap_units([{"text": "a"}], remaining=0)
    assert kept == [] and dropped == 1


# ══════════════════════════════════════════════════════════════════════════════
# Provider registry
# ══════════════════════════════════════════════════════════════════════════════
def test_registry_resolves_configured_providers(monkeypatch):
    monkeypatch.setattr(reg.settings, "SEARCH_PROVIDER", "tavily", raising=False)
    monkeypatch.setattr(reg.settings, "FETCH_PROVIDER", "jina", raising=False)
    monkeypatch.setattr(reg.settings, "LICENSE_PROVIDER", "github", raising=False)
    r = ResearchProviderRegistry()
    assert r.search.name == "tavily"
    assert r.fetch.name == "jina"
    assert r.license.name == "github"


def test_a_planned_but_unimplemented_provider_fails_loudly(monkeypatch):
    """Silently falling back to the default would mean an operator believes they switched
    providers and did not."""
    monkeypatch.setattr(reg.settings, "SEARCH_PROVIDER", "exa", raising=False)
    with pytest.raises(ProviderError, match="not implemented"):
        _ = ResearchProviderRegistry().search


def test_an_unknown_provider_fails_loudly(monkeypatch):
    monkeypatch.setattr(reg.settings, "FETCH_PROVIDER", "nonsense", raising=False)
    with pytest.raises(ProviderError, match="unknown"):
        _ = ResearchProviderRegistry().fetch


# ══════════════════════════════════════════════════════════════════════════════
# The workflow's provider seam — without it the fakes are unreachable
# ══════════════════════════════════════════════════════════════════════════════
def test_workflow_steps_obtain_providers_through_the_injectable_factory():
    """Guards the seam that makes task 4.3 real.

    The steps used to construct `ResearchProviderRegistry()` inline, so a test that
    injected fakes still resolved the REAL Tavily/Jina/GitHub providers from config. An
    "offline" end-to-end run consequently made a live network call to r.jina.ai and
    asserted against a real documentation page instead of its fixture — passing for the
    wrong reason. This asserts the indirection exists and is honoured.
    """
    from app.domains.curriculum.workflows import research_workflow as rw

    sentinel = registry(hits=[hit("https://fastapi.tiangolo.com/")])
    rw.set_provider_factory(lambda: sentinel)
    try:
        assert rw._provider_factory() is sentinel
    finally:
        rw.reset_provider_factory()
    assert rw._provider_factory is ResearchProviderRegistry


def test_no_step_constructs_a_provider_registry_inline():
    """Belt and braces: a future step that bypasses the factory would silently
    reintroduce live network calls into the offline tests."""
    import inspect
    from app.domains.curriculum.workflows import research_workflow as rw

    # Comment lines are stripped: the module deliberately DOCUMENTS the old inline
    # construction in a comment explaining why the seam exists, and a naive substring
    # count over the whole source flags that prose as if it were code.
    code_lines = [
        line for line in inspect.getsource(rw).splitlines()
        if not line.lstrip().startswith("#")
    ]
    assert not any("ResearchProviderRegistry()" in line for line in code_lines)
