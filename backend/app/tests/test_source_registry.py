# Praxis924 — tests for the research source registry (policy layer).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# These are pure-function tests: no network, no DB, no fixtures. That is the point of
# keeping the registry free of I/O — the licensing rules that decide what may enter a
# paid product's content pipeline are exhaustively checkable in milliseconds.

import pytest

from app.domains.curriculum.services import source_registry as reg


# ── Trust tiers (task 2.6: "trust tiers ordered as specified") ───────────────
def test_trust_tiers_are_ordered_as_specified():
    assert reg.TRUST_TIER_OFFICIAL_DOCS == 100
    assert reg.TRUST_TIER_RFC == 95
    assert reg.TRUST_TIER_OFFICIAL_REPO == 90
    assert reg.TRUST_TIER_VENDOR_LEARN == 90
    # The ordering, not just the values — a reordering is the thing that would silently
    # change which of two conflicting sources wins.
    assert (
        reg.TRUST_TIER_OFFICIAL_DOCS
        > reg.TRUST_TIER_RFC
        > reg.TRUST_TIER_OFFICIAL_REPO
        >= reg.TRUST_TIER_VENDOR_LEARN
        > reg.TRUST_TIER_CURATED_BLOG
        > reg.TRUST_TIER_COMMUNITY
    )


def test_phase_2_tiers_are_declared_but_unreachable():
    """Curated/community tiers exist for review, but no Phase 1 source class maps to
    them — nothing can be admitted at 70 or 50 yet."""
    assert reg.TRUST_TIER_CURATED_BLOG not in reg._CLASS_TRUST.values()
    assert reg.TRUST_TIER_COMMUNITY not in reg._CLASS_TRUST.values()


# ── URL pre-gate: admissions ────────────────────────────────────────────────
@pytest.mark.parametrize(
    "url,expected_class,expected_trust",
    [
        ("https://fastapi.tiangolo.com/tutorial/", reg.SOURCE_OFFICIAL_DOCS, 100),
        ("https://docs.python.org/3/library/asyncio.html", reg.SOURCE_OFFICIAL_DOCS, 100),
        ("https://www.rfc-editor.org/rfc/rfc7519", reg.SOURCE_RFC, 95),
        ("https://github.com/tiangolo/fastapi", reg.SOURCE_OFFICIAL_REPO, 90),
        ("https://learn.microsoft.com/en-us/dotnet/", reg.SOURCE_VENDOR_LEARN, 90),
    ],
)
def test_pre_gate_admits_allowlisted_sources(url, expected_class, expected_trust):
    v = reg.classify_url(url)
    assert v.admitted
    assert v.source_class == expected_class
    assert v.trust_tier == expected_trust


def test_repository_licence_is_not_assumed():
    """A repo is admitted with known_license=None: its licence must come from the
    LicenseProvider (the GitHub licenses API), never be guessed from the URL."""
    v = reg.classify_url("https://github.com/pallets/flask")
    assert v.admitted and v.known_license is None


def test_doc_domain_licence_is_a_registry_fact():
    v = reg.classify_url("https://fastapi.tiangolo.com/")
    assert v.admitted and v.known_license == "MIT"


# ── URL pre-gate: rejections (each must cost zero fetches) ──────────────────
@pytest.mark.parametrize(
    "url,reason",
    [
        ("https://random-blog.example.com/post", reg.REASON_NOT_ALLOWLISTED),
        ("http://fastapi.tiangolo.com/", reg.REASON_INSECURE_SCHEME),
        ("", reg.REASON_BAD_URL),
        ("not-a-url", reg.REASON_BAD_URL),
        ("https://", reg.REASON_BAD_URL),
    ],
)
def test_pre_gate_rejects_with_a_countable_reason(url, reason):
    v = reg.classify_url(url)
    assert not v.admitted
    assert v.reason == reason


@pytest.mark.parametrize(
    "url",
    [
        "https://www.youtube.com/watch?v=abc",
        "https://youtu.be/abc",
        "https://m.youtube.com/watch?v=abc",
        "https://stackoverflow.com/questions/1",
        "https://serverfault.com/questions/1",
        "https://dba.stackexchange.com/questions/1",
    ],
)
def test_permanently_blocked_platforms_are_rejected(url):
    """Task 2.5. YouTube (ToS) and the Stack Exchange network (CC BY-SA share-alike)
    are excluded permanently, not deferred."""
    v = reg.classify_url(url)
    assert not v.admitted
    assert v.reason == reg.REASON_BLOCKED_PLATFORM


@pytest.mark.parametrize(
    "url",
    [
        "https://docs.python.org/3/c-api/exceptions.html",
        "https://docs.python.org/3/c-api/structures.html",
    ],
)
def test_c_api_reference_is_rejected_as_wrong_audience(url):
    """docs.python.org is an allowlisted, PSF-2.0 host — but its /c-api/ tree is the
    CPython C-extension reference, never appropriate for a Python-learner lesson pack.
    It must be rejected by URL path alone, before the licence gate would otherwise
    admit it (found 2026-08-20: it became 14 of 17 chunks in an Error Handling and
    Debugging research pack)."""
    v = reg.classify_url(url)
    assert not v.admitted
    assert v.reason == reg.REASON_WRONG_AUDIENCE


def test_c_api_block_is_path_scoped_not_host_wide():
    """The rest of docs.python.org must be unaffected by the /c-api/ exclusion."""
    v = reg.classify_url("https://docs.python.org/3/tutorial/errors.html")
    assert v.admitted and v.source_class == reg.SOURCE_OFFICIAL_DOCS


def test_blocked_platforms_cannot_be_re_admitted_by_config(monkeypatch):
    """The block is checked before every other rule, so widening the licence config
    does not create a path back in."""
    monkeypatch.setattr(
        reg.settings, "RESEARCH_ALLOWED_LICENSES", "MIT,Apache-2.0,CC-BY-SA-4.0", raising=False,
    )
    assert not reg.classify_url("https://stackoverflow.com/questions/1").admitted


def test_forbidden_licence_doc_domain_is_rejected_before_fetch():
    """redis.io and MDN are genuinely official, but publish under CC BY-SA. Because the
    licence is a registry fact, the pre-gate rejects them rather than spending a paid
    fetch on evidence the licence gate would certainly discard."""
    for url in ("https://redis.io/docs/", "https://developer.mozilla.org/en-US/docs/Web/API"):
        v = reg.classify_url(url)
        assert not v.admitted
        assert v.reason == reg.REASON_LICENSE_FORBIDDEN


# ── Licence gate ────────────────────────────────────────────────────────────
@pytest.mark.parametrize("spdx", ["MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause"])
def test_permissive_licences_admitted(spdx):
    assert reg.evaluate_license(spdx).admitted


@pytest.mark.parametrize(
    "spdx",
    ["GPL-3.0", "GPL-2.0", "AGPL-3.0", "LGPL-3.0", "CC-BY-SA-4.0", "SSPL-1.0", "BUSL-1.1"],
)
def test_copyleft_and_share_alike_rejected(spdx):
    v = reg.evaluate_license(spdx)
    assert not v.admitted
    assert v.reason == reg.REASON_LICENSE_FORBIDDEN


@pytest.mark.parametrize("raw", [None, "", "   ", "NOASSERTION", "unknown", "other"])
def test_unknown_licence_is_forbidden_not_permitted(raw):
    """The single most important rule here. "Licence not detected" is the COMMON case
    for a scraped page; defaulting it to permitted would quietly ingest everything."""
    v = reg.evaluate_license(raw)
    assert not v.admitted
    assert v.reason == reg.REASON_LICENSE_UNKNOWN


def test_unrecognised_licence_string_is_rejected():
    v = reg.evaluate_license("Weird-Custom-License-1.0")
    assert not v.admitted
    assert v.reason == reg.REASON_LICENSE_NOT_PERMITTED


@pytest.mark.parametrize(
    "raw,canonical",
    [
        ("mit", "MIT"), ("MIT License", "MIT"), ("Apache 2.0", "Apache-2.0"),
        ("apache-2.0", "Apache-2.0"), ("bsd 3-clause", "BSD-3-Clause"),
        ("GPLv3", "GPL-3.0"), ("cc-by-sa", "CC-BY-SA-4.0"),
    ],
)
def test_spdx_aliases_are_canonicalised(raw, canonical):
    """A detector returning "Apache 2.0" must not be mistaken for an unknown licence.
    That failure would look exactly like a licensing problem while actually being a
    string-format problem — and it would silently reject whole source classes."""
    assert reg.normalize_spdx(raw) == canonical


# ── Config may narrow policy, never widen it ────────────────────────────────
def test_config_can_narrow_the_permitted_set(monkeypatch):
    monkeypatch.setattr(reg.settings, "RESEARCH_ALLOWED_LICENSES", "MIT", raising=False)
    assert reg.evaluate_license("MIT").admitted
    assert not reg.evaluate_license("Apache-2.0").admitted


def test_config_cannot_widen_into_forbidden_licences(monkeypatch):
    """An operator (or a bad merge) listing a copyleft licence must not be able to admit
    it. Forbidden is checked before the permitted set, unconditionally."""
    monkeypatch.setattr(
        reg.settings, "RESEARCH_ALLOWED_LICENSES", "MIT,GPL-3.0,CC-BY-SA-4.0", raising=False,
    )
    assert reg.evaluate_license("GPL-3.0").reason == reg.REASON_LICENSE_FORBIDDEN
    assert reg.evaluate_license("CC-BY-SA-4.0").reason == reg.REASON_LICENSE_FORBIDDEN
    assert reg.permitted_licenses().isdisjoint({"GPL-3.0", "CC-BY-SA-4.0"})


def test_empty_config_falls_back_to_the_registry_default(monkeypatch):
    monkeypatch.setattr(reg.settings, "RESEARCH_ALLOWED_LICENSES", "", raising=False)
    assert reg.evaluate_license("MIT").admitted
    assert reg.evaluate_license("BSD-3-Clause").admitted


def test_permitted_set_never_intersects_forbidden(monkeypatch):
    """Invariant, whatever the config says."""
    for cfg in ("", "MIT", "MIT,GPL-3.0", "GPL-3.0,AGPL-3.0", "Apache-2.0,CC-BY-SA-4.0"):
        monkeypatch.setattr(reg.settings, "RESEARCH_ALLOWED_LICENSES", cfg, raising=False)
        assert reg.permitted_licenses().isdisjoint(reg._FORBIDDEN)


# ── Evidence vocabulary ─────────────────────────────────────────────────────
def test_evidence_types_cover_the_normalisation_schema():
    assert set(reg.EVIDENCE_TYPES) == {
        "fact", "example", "code", "warning", "api", "best_practice", "reference",
    }


def test_trust_for_class_is_none_for_unknown_class():
    assert reg.trust_for_class("made_up") is None
    assert reg.trust_for_class(None) is None
    assert reg.trust_for_class(reg.SOURCE_OFFICIAL_DOCS) == 100
