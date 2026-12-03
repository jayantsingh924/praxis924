# Praxis924 — research source registry: trust tiers, the URL pre-gate, and licence policy.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The POLICY layer of research-augmented generation. Pure constants and pure functions:
# no network, no database, no LLM. That is what makes it exhaustively unit-testable and
# what makes its answers reproducible — two runs over the same URL must always agree.
#
# It answers exactly three questions, in this order:
#
#   1. classify_url(url)     — is this candidate worth FETCHING at all?   (no network)
#   2. evaluate_license(...) — may we use what we fetched?                (no network)
#   3. trust weights         — how much does it count against other sources?
#
# Step 1 runs BEFORE any fetch on purpose (design D14). Deciding "is this an official
# documentation domain / an official repo / an RFC?" needs no network call, so a rejected
# candidate costs nothing at all rather than costing a paid fetch. The licence gate then
# runs after the fetch, because a licence cannot always be known from a URL.
#
# What this module is NOT: it does not DETECT licences. Detection is mechanism and varies
# per source type (the GitHub licenses API for repos, registry facts for doc domains, an
# SPDX file parser later) — it lives behind `LicenseProvider`. Policy — which SPDX ids are
# permitted and that unknown means forbidden — lives here and does not change when a new
# detection mechanism is added.

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from app.core.config import settings

logger = logging.getLogger("Praxis924.Research")


# ══════════════════════════════════════════════════════════════════════════════
# Trust tiers (design D3)
# ══════════════════════════════════════════════════════════════════════════════
# Higher wins. Conflicts between sources are resolved by tier ALONE — the LLM never
# arbitrates which of two contradicting sources is right, because that is precisely
# where it is least reliable and most confident. Tier ordering is reviewable policy,
# so it belongs in code, and it is free to evaluate.
TRUST_TIER_OFFICIAL_DOCS = 100
TRUST_TIER_RFC = 95
TRUST_TIER_OFFICIAL_REPO = 90
TRUST_TIER_VENDOR_LEARN = 90
# Phase 2 only. Declared so the ordering is visible and reviewable now, but no Phase 1
# source class maps to them, so nothing can be admitted at these tiers yet.
TRUST_TIER_CURATED_BLOG = 70
TRUST_TIER_COMMUNITY = 50


# ══════════════════════════════════════════════════════════════════════════════
# Normalized evidence vocabulary (design D10)
# ══════════════════════════════════════════════════════════════════════════════
# Every admitted source is converted into units of these types before any prompt sees
# it, so a consumer can ask for the KIND of evidence it needs: Practical Example wants
# `code` and `example`, not prose.
EVIDENCE_TYPES = (
    "fact", "example", "code", "warning", "api", "best_practice", "reference",
)


# ══════════════════════════════════════════════════════════════════════════════
# Source classes
# ══════════════════════════════════════════════════════════════════════════════
SOURCE_OFFICIAL_DOCS = "official_docs"
SOURCE_RFC = "rfc"
SOURCE_OFFICIAL_REPO = "official_repo"
SOURCE_VENDOR_LEARN = "vendor_learn"

_CLASS_TRUST = {
    SOURCE_OFFICIAL_DOCS: TRUST_TIER_OFFICIAL_DOCS,
    SOURCE_RFC: TRUST_TIER_RFC,
    SOURCE_OFFICIAL_REPO: TRUST_TIER_OFFICIAL_REPO,
    SOURCE_VENDOR_LEARN: TRUST_TIER_VENDOR_LEARN,
}

# Documentation domains carry their licence as a REGISTRY FACT rather than something to
# be detected: these projects publish under a known licence, and asking a fetcher to
# re-derive it from page text would land in the "cannot positively identify" branch and
# reject the whole class. `None` means "the licence gate must supply it" — currently
# only repositories, where the GitHub licenses API is authoritative.
_OFFICIAL_DOC_DOMAINS: dict[str, str | None] = {
    # Python / FastAPI stack
    "docs.python.org": "PSF-2.0",
    "fastapi.tiangolo.com": "MIT",
    "docs.pydantic.dev": "MIT",
    "docs.sqlalchemy.org": "MIT",
    "alembic.sqlalchemy.org": "MIT",
    "www.postgresql.org": "PostgreSQL",
    "redis.io": "CC-BY-SA-4.0",   # rejected by the licence gate; see FORBIDDEN below
    "docs.docker.com": "Apache-2.0",
    # JS / TS stack
    "developer.mozilla.org": "CC-BY-SA-2.5",  # also share-alike -> rejected
    "nextjs.org": "MIT",
    "react.dev": "CC-BY-4.0",
    "www.typescriptlang.org": "Apache-2.0",
    "tailwindcss.com": "MIT",
}

_VENDOR_LEARN_DOMAINS: dict[str, str | None] = {
    "learn.microsoft.com": "CC-BY-4.0",
    "cloud.google.com": "CC-BY-4.0",
    "docs.aws.amazon.com": None,
}

# RFCs and formal specifications. Unrestricted by policy for our purposes: we extract
# facts and API/protocol semantics, never republish the document.
_RFC_DOMAINS: dict[str, str | None] = {
    "www.rfc-editor.org": "RFC",
    "datatracker.ietf.org": "RFC",
    "www.w3.org": "W3C",
    "spec.openapis.org": "Apache-2.0",
}

# Repository hosts. The licence is NOT assumed — it comes from the licence gate, fed by
# the GitHub licenses API, which returns an authoritative SPDX id.
_REPO_HOSTS = frozenset({"github.com", "raw.githubusercontent.com"})


# ══════════════════════════════════════════════════════════════════════════════
# Hard blocks — task 2.5
# ══════════════════════════════════════════════════════════════════════════════
# NOT configurable, and that is the point. These are excluded permanently, not deferred:
#
#   * YouTube — its Terms of Service prohibit transcript extraction. (Using YouTube for
#     metadata discovery only — "which demos are popular" — ingests no text and is not
#     what this blocks.)
#   * Stack Overflow / Stack Exchange — CC BY-SA is share-alike, which would push its
#     terms onto derived lesson content. The project's planned content distribution model
#     does not accept that share-alike obligation, so this is a licence policy, not a preference.
#
# Deliberately checked before every other rule so no allowlist entry, config value, or
# future source class can re-admit them.
_BLOCKED_HOSTS = frozenset({
    "youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be",
    "stackoverflow.com", "www.stackoverflow.com",
    "stackexchange.com", "www.stackexchange.com",
    "serverfault.com", "superuser.com", "askubuntu.com",
})
_BLOCKED_SUFFIXES = (".stackexchange.com",)

# Path-scoped exclusions on an otherwise-allowlisted documentation host. Not a host
# block: docs.python.org is exactly the right host for a Python curriculum, but its
# /c-api/ tree is the CPython C-extension API reference (PyErr_SetString, PyObject*,
# "Part of the Stable ABI") — written for people embedding or extending the
# interpreter in C, not for any Python-learner lesson this platform builds. It is
# real, permissively-licensed (PSF-2.0) and passes every other check, which is exactly
# why the pre-gate has to name it explicitly rather than rely on the licence/trust
# gates to catch it. Found 2026-08-20: it out-ranked docs.python.org's own
# tutorial/errors.html in search results for the "Error Handling and Debugging" path
# and became 14 of that pack's 17 chunks — wrong audience, not wrong licence, so
# neither existing gate would ever have caught it.
_BLOCKED_PATH_PREFIXES: dict[str, tuple[str, ...]] = {
    "docs.python.org": ("/3/c-api/", "/c-api/"),
}


def _is_blocked_path(host: str, path: str) -> bool:
    return any((path or "").startswith(p) for p in _BLOCKED_PATH_PREFIXES.get(host, ()))


# ══════════════════════════════════════════════════════════════════════════════
# Licence policy — task 2.3 / 2.4
# ══════════════════════════════════════════════════════════════════════════════
# Phase 1 default permitted set. Permissive only.
_DEFAULT_PERMITTED = frozenset({
    "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause",
    # Documentation-specific licences that are permissive (attribution, no share-alike).
    "PSF-2.0", "PostgreSQL", "CC-BY-4.0", "ISC",
    # Formal specifications.
    "RFC", "W3C",
})

# EXPLICITLY forbidden, and unconditionally so. Copyleft (GPL family) and share-alike
# (CC BY-SA) both propagate their terms to derived work, which is incompatible with the
# project's planned content distribution model. Checked BEFORE the permitted set, so no
# config value can admit them — config may narrow policy, never widen it.
_FORBIDDEN = frozenset({
    "GPL-2.0", "GPL-3.0", "GPL-2.0-only", "GPL-3.0-only",
    "GPL-2.0-or-later", "GPL-3.0-or-later",
    "AGPL-3.0", "AGPL-3.0-only", "AGPL-3.0-or-later",
    "LGPL-2.1", "LGPL-3.0",
    "CC-BY-SA-2.5", "CC-BY-SA-3.0", "CC-BY-SA-4.0",
    "SSPL-1.0", "BUSL-1.1",
})

# Common spellings mapped onto canonical SPDX ids. A detector that returns "Apache 2.0"
# or "apache-2.0" must not be treated as an unknown licence and rejected — that failure
# looks identical to a licensing problem while actually being a string-format problem.
_SPDX_ALIASES = {
    "apache2": "Apache-2.0", "apache 2.0": "Apache-2.0", "apache-2": "Apache-2.0",
    "apache license 2.0": "Apache-2.0",
    "bsd": "BSD-3-Clause", "bsd-3": "BSD-3-Clause", "bsd 3-clause": "BSD-3-Clause",
    "bsd-2": "BSD-2-Clause", "bsd 2-clause": "BSD-2-Clause",
    "mit license": "MIT", "the mit license": "MIT",
    "gpl-2": "GPL-2.0", "gpl-3": "GPL-3.0", "gplv2": "GPL-2.0", "gplv3": "GPL-3.0",
    "agpl": "AGPL-3.0", "agplv3": "AGPL-3.0",
    "cc-by-sa": "CC-BY-SA-4.0", "cc by-sa 4.0": "CC-BY-SA-4.0",
    "cc-by": "CC-BY-4.0", "cc by 4.0": "CC-BY-4.0",
    "psf": "PSF-2.0", "python-2.0": "PSF-2.0",
}

# Rejection reason codes. Stable strings, not prose: they are counted per research run
# (ResearchRun.pre_gate_rejected / license_rejected) and an over-filtering rule has to be
# identifiable from the logs, not guessed at.
REASON_BLOCKED_PLATFORM = "blocked_platform"
REASON_WRONG_AUDIENCE = "wrong_audience_path"
REASON_NOT_ALLOWLISTED = "not_allowlisted"
REASON_BAD_URL = "bad_url"
REASON_INSECURE_SCHEME = "insecure_scheme"
REASON_LICENSE_FORBIDDEN = "license_forbidden"
REASON_LICENSE_UNKNOWN = "license_unknown"
REASON_LICENSE_NOT_PERMITTED = "license_not_permitted"


@dataclass(frozen=True)
class UrlVerdict:
    """Result of the pre-fetch URL gate. `admitted` is the only thing a caller may act
    on; `reason` exists so a rejection is countable and diagnosable."""
    admitted: bool
    url: str
    host: str = ""
    source_class: str | None = None
    trust_tier: int | None = None
    # The licence known from registry facts, if any. None means "ask the LicenseProvider".
    known_license: str | None = None
    reason: str | None = None


@dataclass(frozen=True)
class LicenseVerdict:
    admitted: bool
    spdx: str | None = None
    reason: str | None = None


def permitted_licenses() -> frozenset[str]:
    """The effective permitted set: the registry default, optionally NARROWED by
    `RESEARCH_ALLOWED_LICENSES`, always minus the forbidden set.

    Config can restrict policy but never widen it. That asymmetry is deliberate — an
    operator (or a bad merge) editing an env var must not be able to admit GPL or
    CC BY-SA into the content pipeline under the current distribution policy.
    """
    configured = {
        part.strip()
        for part in (settings.RESEARCH_ALLOWED_LICENSES or "").split(",")
        if part.strip()
    }
    effective = (_DEFAULT_PERMITTED & configured) if configured else set(_DEFAULT_PERMITTED)
    return frozenset(effective - _FORBIDDEN)


def normalize_spdx(raw: str | None) -> str | None:
    """Canonicalise a licence string. Returns None for blank/unrecognisable input, which
    callers MUST treat as unknown-and-therefore-forbidden, never as permitted."""
    if not raw:
        return None
    text = raw.strip()
    if not text:
        return None
    lowered = text.lower()
    if lowered in ("noassertion", "unknown", "other", "none", "null"):
        return None
    if lowered in _SPDX_ALIASES:
        return _SPDX_ALIASES[lowered]
    # Case-insensitive match against the ids we actually know, so "mit" -> "MIT".
    for known in (*_DEFAULT_PERMITTED, *_FORBIDDEN):
        if lowered == known.lower():
            return known
    return text  # unrecognised but non-empty: evaluate_license will reject it


def is_blocked_host(host: str) -> bool:
    """Permanently excluded platforms. Checked before everything else."""
    h = (host or "").lower().lstrip(".")
    if h in _BLOCKED_HOSTS:
        return True
    return any(h.endswith(suffix) for suffix in _BLOCKED_SUFFIXES)


def classify_url(url: str) -> UrlVerdict:
    """The PRE-FETCH gate (task 2.2). Pure: no network, no DB.

    Admits a candidate only if its host is an allowlisted documentation domain, an
    allowlisted vendor-learn domain, an RFC/spec domain, or a repository host. Anything
    else is rejected for the cost of a string comparison, which is the whole point —
    rejected candidates must never reach a paid fetch.
    """
    raw = (url or "").strip()
    if not raw:
        return UrlVerdict(False, raw, reason=REASON_BAD_URL)
    try:
        parts = urlsplit(raw)
    except ValueError:
        return UrlVerdict(False, raw, reason=REASON_BAD_URL)

    host = (parts.hostname or "").lower()
    if not host or not parts.scheme:
        return UrlVerdict(False, raw, reason=REASON_BAD_URL)

    # HTTPS only. Evidence that arrives over plain HTTP is tamperable in transit, and it
    # would be stored, cited to learners, and treated as authoritative.
    if parts.scheme.lower() != "https":
        return UrlVerdict(False, raw, host=host, reason=REASON_INSECURE_SCHEME)

    # Hard blocks first, so no later rule can re-admit them.
    if is_blocked_host(host):
        return UrlVerdict(False, raw, host=host, reason=REASON_BLOCKED_PLATFORM)

    # Path-scoped exclusion on an otherwise-trusted host — checked before the
    # doc-domain table so a wrong-audience page never reaches the licence gate
    # (it would pass; PSF-2.0 is permitted) and never gets counted as admitted.
    if _is_blocked_path(host, parts.path or ""):
        return UrlVerdict(False, raw, host=host, reason=REASON_WRONG_AUDIENCE)

    for table, source_class in (
        (_OFFICIAL_DOC_DOMAINS, SOURCE_OFFICIAL_DOCS),
        (_RFC_DOMAINS, SOURCE_RFC),
        (_VENDOR_LEARN_DOMAINS, SOURCE_VENDOR_LEARN),
    ):
        if host not in table:
            continue
        known = table[host]
        # When the licence is a registry FACT and that licence is forbidden, reject
        # HERE rather than after fetching. Some genuinely-official documentation sites
        # publish under CC BY-SA (redis.io, MDN); admitting them would spend a paid
        # fetch on evidence the licence gate is guaranteed to throw away, which defeats
        # the reason this gate runs before the network at all. They stay listed rather
        # than deleted so the rejection is explicit and countable instead of looking
        # like a domain nobody thought about.
        if known is not None:
            verdict = evaluate_license(known, url=raw)
            if not verdict.admitted:
                return UrlVerdict(False, raw, host=host, source_class=source_class,
                                  known_license=known, reason=verdict.reason)
        return UrlVerdict(
            True, raw, host=host, source_class=source_class,
            trust_tier=_CLASS_TRUST[source_class], known_license=known,
        )

    if host in _REPO_HOSTS:
        return UrlVerdict(
            True, raw, host=host, source_class=SOURCE_OFFICIAL_REPO,
            trust_tier=TRUST_TIER_OFFICIAL_REPO, known_license=None,
        )

    return UrlVerdict(False, raw, host=host, reason=REASON_NOT_ALLOWLISTED)


def evaluate_license(raw_license: str | None, *, url: str = "") -> LicenseVerdict:
    """The POST-FETCH licence gate (task 2.3). Pure: no network, no DB.

    **Unknown means forbidden.** "Licence not detected" is the common case for a scraped
    page, so defaulting it to permitted would quietly ingest everything — the default has
    to fail safe. Every rejection is logged with its reason so an over-filtering rule is
    visible rather than looking like a thin corpus.
    """
    spdx = normalize_spdx(raw_license)
    if spdx is None:
        logger.info(
            "research licence rejected reason=%s spdx=%s url=%s",
            REASON_LICENSE_UNKNOWN, raw_license or "-", url or "-",
        )
        return LicenseVerdict(False, None, REASON_LICENSE_UNKNOWN)

    # Forbidden beats everything, including a config that lists it.
    if spdx in _FORBIDDEN:
        logger.info(
            "research licence rejected reason=%s spdx=%s url=%s",
            REASON_LICENSE_FORBIDDEN, spdx, url or "-",
        )
        return LicenseVerdict(False, spdx, REASON_LICENSE_FORBIDDEN)

    if spdx not in permitted_licenses():
        logger.info(
            "research licence rejected reason=%s spdx=%s url=%s",
            REASON_LICENSE_NOT_PERMITTED, spdx, url or "-",
        )
        return LicenseVerdict(False, spdx, REASON_LICENSE_NOT_PERMITTED)

    return LicenseVerdict(True, spdx, None)


def trust_for_class(source_class: str | None) -> int | None:
    """Trust weight for an admitted source class, or None if the class is unknown."""
    return _CLASS_TRUST.get(source_class or "")


# ══════════════════════════════════════════════════════════════════════════════
# Composite ranking (design D3/D4)
# ══════════════════════════════════════════════════════════════════════════════
# Weights live here, beside the trust tiers, because they are the same kind of thing:
# reviewable policy. Keeping them out of the retrieval query also means they are unit
# testable with no database at all.
#
# Calibrated against one requirement from the spec: a higher-trust source must beat a
# *marginally* closer semantic match, but must NOT beat a clearly better one. With
# W_TRUST = 0.30 the gap between official docs (100) and a repo (90) is 0.03, so a
# cosine advantage under ~0.03 loses to trust and anything larger wins. If these ever
# need retuning it is a one-line change with a test, not a prompt rewrite.
W_TRUST = 0.30
W_VERSION = 0.10
W_OBJECTIVE = 0.08
# Deliberately large: at equal trust a fresh pack must always beat a stale one. It is a
# penalty rather than an exclusion because a stale pack still grounds a lesson better
# than nothing, and generation records that the evidence was stale.
STALE_PENALTY = 0.25
# Keyword and first-N hits carry no similarity. 0.5 is a neutral midpoint — scoring them
# 0 would make any vector hit automatically win, and 1.0 would do the reverse.
NEUTRAL_SEMANTIC = 0.5


def _objective_overlap(objective: str | None, *fields: str | None) -> bool:
    """True when any word of the objective (4+ chars) appears in any classification
    field. Deliberately crude: this is a tie-breaker worth 0.08, and a heavier matcher
    here would be a second, undocumented relevance model competing with the embeddings."""
    if not objective:
        return False
    terms = {w for w in re.findall(r"[A-Za-z0-9]+", objective.lower()) if len(w) >= 4}
    if not terms:
        return False
    haystack = " ".join(f.lower() for f in fields if f)
    return any(t in haystack for t in terms)


def composite_rank(
    *,
    semantic: float | None,
    trust_tier: int | None,
    chunk_version: str | None = None,
    requested_version: str | None = None,
    objective: str | None = None,
    topic: str | None = None,
    skill: str | None = None,
    concept: str | None = None,
    is_stale: bool = False,
) -> float:
    """Deterministic rank for one candidate chunk. Pure: same inputs, same output.

    Determinism is the point (design D3). Ordering that depends on an LLM's opinion
    cannot be reproduced, reviewed, or tested — and source conflict is exactly where a
    model is least reliable and most confident.

    `trust_tier = None` (an admin-uploaded dataset chunk) is treated as
    TRUST_TIER_OFFICIAL_DOCS, NOT as zero. An operator who uploaded a dataset chose that
    content deliberately; it must not be pushed below a scraped documentation page just
    because the scraper happens to record a tier and the upload path does not.
    """
    tier = TRUST_TIER_OFFICIAL_DOCS if trust_tier is None else trust_tier
    rank = (NEUTRAL_SEMANTIC if semantic is None else float(semantic))
    rank += (tier / 100.0) * W_TRUST
    if requested_version and chunk_version and chunk_version == requested_version:
        rank += W_VERSION
    if _objective_overlap(objective, topic, skill, concept):
        rank += W_OBJECTIVE
    if is_stale:
        rank -= STALE_PENALTY
    return rank
