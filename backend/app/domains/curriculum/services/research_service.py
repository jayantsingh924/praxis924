# Praxis924 — research orchestration: discover -> gate -> normalize -> chunk.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The logic layer between the providers (research_providers.py) and the durable workflow
# (research_workflow.py). It consumes only the three provider INTERFACES and the policy
# functions from source_registry — it never names Tavily, Jina, or GitHub.
#
# Pipeline for one pack:
#
#   discover()          search -> URL pre-gate            (no fetch for rejects)
#   ingest_source()     fetch -> licence gate -> normalize -> exclusions -> chunks
#
# ⚠️ NORMALISATION IS DETERMINISTIC — no LLM call anywhere in research.
#
# The design allowed escalating to an LLM if typing evidence needed it. It does not:
# fenced code blocks, headings, admonitions and API signatures are all recoverable from
# the extracted markdown by pattern. Keeping it deterministic buys three things that
# matter more than marginally better typing:
#   * research costs ZERO generation quota, which is the scarcest resource here;
#   * the fetch step can safely allow RETRIES (task 4.11) — a retried LLM call would burn
#     quota, so mixing one into this step would force retries off and make a transient
#     network blip lose the whole source;
#   * identical inputs give identical chunks, so a re-run is diffable.
# If typing ever does need a model, it must become its OWN step with retries disabled.

from __future__ import annotations

import logging
import re

from app.core.config import settings
from app.domains.curriculum.services import source_registry as reg
from app.domains.curriculum.services.research_providers import FetchedDoc, ProviderError, ResearchProviderRegistry, SearchHit

logger = logging.getLogger("Praxis924.Research")

# Per-unit ceiling, matching the existing MAX_CHUNK_CHARS for uploaded datasets so both
# corpora produce comparable retrieval granularity.
MAX_UNIT_CHARS = 2000
# Below this a unit is noise — a heading with no body, a stray nav label that survived
# extraction. Storing them dilutes retrieval and burns embedding calls.
MIN_UNIT_CHARS = 120


# ══════════════════════════════════════════════════════════════════════════════
# Discover — task 4.5
# ══════════════════════════════════════════════════════════════════════════════
def build_queries(*, technology: str, path_name: str, version: str | None,
                  path_type: str | None = None) -> list[str]:
    """Search queries for one Learning Path. Deliberately few: each costs money, and
    discovery breadth is bounded by the URL pre-gate anyway.

    The "github official repository" query is skipped for a `core_language` path
    (loops, functions, control structures, ...): there is no third-party project
    to find an official repository FOR — the language's own docs already cover it,
    via the other two queries. Found 2026-08-18: for `control-structures-and-
    functions`, this exact query ("Python Control Structures and Functions github
    official repository") matched `github.com/python-control/python-control` — a
    real, legitimately-licensed, but semantically unrelated control-THEORY library
    that happens to share the word "control". The pre-gate correctly admits it (the
    repo IS real and permissively licensed); nothing downstream checks whether the
    CONTENT is relevant to the lesson, so it silently became the pack's only
    non-tutorial source. `path_type` is only partially populated today (NULL on
    most existing paths) — NULL keeps the current behavior rather than guessing at
    a path this signal was never recorded for."""
    subject = " ".join(p for p in (technology, path_name) if p).strip()
    versioned = f"{subject} {version}".strip() if version else subject
    queries = [
        f"{versioned} official documentation",
        f"{subject} official documentation tutorial",
    ]
    if path_type != "core_language":
        queries.append(f"{subject} github official repository")
    return queries


def discover(
    providers: ResearchProviderRegistry,
    *,
    technology: str,
    path_name: str,
    version: str | None,
    limit_per_query: int = 8,
    path_type: str | None = None,
) -> dict:
    """Search, then run the URL pre-gate on every hit.

    Returns REFERENCES and counts only — never page content — so the result is safe to
    return from a DBOS step. Rejected candidates cost zero fetches, which is the entire
    reason the gate runs here rather than after fetching.
    """
    admitted: list[dict] = []
    seen: set[str] = set()
    discovered = 0
    pre_gate_rejected = 0
    reject_reasons: dict[str, int] = {}

    for query in build_queries(technology=technology, path_name=path_name, version=version,
                               path_type=path_type):
        try:
            hits: list[SearchHit] = providers.search.search(query, limit=limit_per_query)
        except ProviderError as exc:
            # One failed query must not lose the whole run — the other queries may still
            # produce a usable corpus. A total failure surfaces as zero admitted sources.
            logger.warning("research discover query failed query=%s err=%s", query, exc)
            continue

        for hit in hits:
            discovered += 1
            if hit.url in seen:
                continue
            seen.add(hit.url)
            verdict = reg.classify_url(hit.url)
            if not verdict.admitted:
                pre_gate_rejected += 1
                reject_reasons[verdict.reason or "unknown"] = (
                    reject_reasons.get(verdict.reason or "unknown", 0) + 1
                )
                continue
            admitted.append({
                "url": verdict.url,
                "title": hit.title,
                "source_class": verdict.source_class,
                "trust_tier": verdict.trust_tier,
                "known_license": verdict.known_license,
            })

    return {
        "admitted": admitted,
        "discovered": discovered,
        "pre_gate_rejected": pre_gate_rejected,
        "reject_reasons": reject_reasons,
    }


# ══════════════════════════════════════════════════════════════════════════════
# Licence gate — task 4.4
# ══════════════════════════════════════════════════════════════════════════════
def resolve_license(providers: ResearchProviderRegistry, ref: dict) -> reg.LicenseVerdict:
    """Registry fact first, provider detection second.

    A documentation domain publishes under a known licence, so asking a detector to
    re-derive it would land in the unknown-and-therefore-forbidden branch and reject the
    whole class. Repositories are the opposite: their licence is never assumed, it comes
    from the provider (the GitHub licenses API), which is authoritative.
    """
    known = ref.get("known_license")
    if known:
        return reg.evaluate_license(known, url=ref["url"])
    try:
        info = providers.license.detect(ref["url"])
    except ProviderError as exc:
        # A detection OUTAGE is not a licence verdict. Treated as unknown (therefore
        # rejected) for this run, and logged as a fault so it is not mistaken for a
        # strict gate — the source can be admitted on a later run.
        logger.warning("research licence detection failed url=%s err=%s", ref["url"], exc)
        return reg.LicenseVerdict(False, None, reg.REASON_LICENSE_UNKNOWN)
    return reg.evaluate_license(info.spdx if info else None, url=ref["url"])


# ══════════════════════════════════════════════════════════════════════════════
# Normalize — task 4.7
# ══════════════════════════════════════════════════════════════════════════════
_FENCE = re.compile(r"```[^\n]*\n(.*?)```", re.S)
_HEADING = re.compile(r"^#{1,6}\s+(.+)$", re.M)
_WARN_WORDS = ("warning", "caution", "deprecated", "danger", "note:", "important")
_BEST_WORDS = ("best practice", "recommended", "prefer", "should", "avoid")
_API_PAT = re.compile(r"\b[A-Za-z_][A-Za-z0-9_.]*\s*\([^)]*\)")
# Boilerplate that survives even a good extractor.
_NOISE = re.compile(
    r"^(on this page|table of contents|edit this page|was this helpful|copyright|"
    r"skip to (main )?content|search\b|menu\b)", re.I,
)


def _classify_unit(text: str) -> str:
    """Assign one EVIDENCE_TYPE. Rule-ordered, not scored: the first matching rule wins,
    so the outcome is explainable — "this is `code` because it was a fenced block", not
    "it scored 0.7 on codeness"."""
    lowered = text.lower()
    if any(w in lowered for w in _WARN_WORDS):
        return "warning"
    if any(w in lowered for w in _BEST_WORDS):
        return "best_practice"
    if _API_PAT.search(text):
        return "api"
    return "fact"


def normalize(doc: FetchedDoc, *, evidence_topic: str | None = None) -> list[dict]:
    """Turn extracted markdown into typed evidence units.

    No raw HTML survives: the fetch provider returns text, and anything that still looks
    like boilerplate is dropped here. Units carry `topic`/`skill`/`concept` — cheap to
    fill now and the seam that lets the deferred knowledge graph be derived from stored
    chunks later instead of re-researching everything.
    """
    text = doc.text or ""
    units: list[dict] = []

    # Fenced code first, and REMOVED from the prose stream afterwards. Leaving it in
    # would duplicate every snippet as both `code` and `fact`, doubling storage and
    # letting the same content win twice in retrieval.
    for match in _FENCE.finditer(text):
        body = match.group(1).strip()
        if len(body) >= 40:
            units.append({"text": body[:MAX_UNIT_CHARS], "evidence_type": "code"})
    prose = _FENCE.sub("\n\n", text)

    # Split on headings so a unit is a coherent section rather than an arbitrary window.
    positions = [m.start() for m in _HEADING.finditer(prose)]
    segments = []
    if positions:
        bounds = positions + [len(prose)]
        segments = [prose[bounds[i]:bounds[i + 1]] for i in range(len(positions))]
    else:
        segments = [prose]

    for seg in segments:
        heading_match = _HEADING.match(seg.strip())
        heading = heading_match.group(1).strip() if heading_match else ""
        body = _HEADING.sub("", seg).strip()
        body = "\n".join(
            line for line in body.splitlines() if not _NOISE.match(line.strip())
        ).strip()
        if len(body) < MIN_UNIT_CHARS:
            continue
        units.append({
            "text": body[:MAX_UNIT_CHARS],
            "evidence_type": _classify_unit(body),
            "concept": heading[:160] or None,
        })

    for unit in units:
        unit.setdefault("concept", None)
        unit["topic"] = (evidence_topic or None)
        unit["skill"] = None
    return units


# ══════════════════════════════════════════════════════════════════════════════
# Exclusion filtering — task 4.8
# ══════════════════════════════════════════════════════════════════════════════
def filter_exclusions(units: list[dict], exclusions: list[str]) -> tuple[list[dict], int]:
    """Drop units covering topics reserved for SIBLING learning paths.

    Filtered at pack-build time, not only in the prompt. Official documentation covers
    neighbouring topics by nature, so admitted evidence WILL contain the material a
    lesson is supposed to leave to its siblings — and a model that sees it in its
    evidence leaks it. Removing it here removes the temptation; the prompt-level
    directive stays as defence in depth.
    """
    terms = [e.strip().lower() for e in (exclusions or []) if e and e.strip()]
    if not terms:
        return units, 0
    kept, dropped = [], 0
    for unit in units:
        haystack = f"{unit.get('text', '')} {unit.get('concept') or ''}".lower()
        if any(term in haystack for term in terms):
            dropped += 1
            continue
        kept.append(unit)
    return kept, dropped


# ══════════════════════════════════════════════════════════════════════════════
# Version pin — task 4.6
# ══════════════════════════════════════════════════════════════════════════════
def apply_version(units: list[dict], version: str | None) -> list[dict]:
    """Tag every unit with the pack's pinned version. One version per pack, never mixed:
    two versions' docs in one corpus produce a lesson that contradicts itself, and
    neither the review loop nor a validator can detect that."""
    for unit in units:
        unit["pinned_version"] = version
    return units


def cap_units(units: list[dict], *, remaining: int) -> tuple[list[dict], int]:
    """Enforce the per-pack ceiling. Returns (kept, dropped_for_cap).

    A silent truncation would read as "this is everything we found", so the caller logs
    the dropped count.
    """
    if remaining <= 0:
        return [], len(units)
    if len(units) <= remaining:
        return units, 0
    return units[:remaining], len(units) - remaining


def max_chunks_per_pack() -> int:
    return max(1, int(settings.RESEARCH_MAX_CHUNKS_PER_PACK))
