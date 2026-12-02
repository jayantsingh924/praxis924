# Praxis924 — research provider interfaces, registry, and implementations.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# THREE interfaces, not one (design D14): search, fetch and licence detection are
# separate concerns with different failure modes and different swap pressure.
#
#   SearchProvider.search(query, limit)  -> [SearchHit]      which URLs exist
#   FetchProvider.fetch(url)             -> FetchedDoc       clean text for one URL
#   LicenseProvider.detect(url)          -> LicenseInfo|None SPDX id for a source
#
# Search quality on documentation sites is the thing most likely to need retuning;
# extraction is comparatively stable; and licence DETECTION varies per source type while
# licence POLICY does not (that lives in source_registry.py and is never touched here).
# Bundling them would mean changing one forces revalidating the others.
#
# The workflow never names a concrete provider — it asks the registry. Swapping Tavily
# for Exa is a config change, not a code change.
#
# ⚠️ `FetchedDoc` is a PAYLOAD. It must never be returned from a DBOS step: DBOS
# checkpoints step return values into Postgres, and megabytes of fetched pages per run
# would land in the same database that holds learner data on a 50 GiB volume. See the
# per-source step in research_workflow.py — the payload is created, consumed and dropped
# entirely inside one step.

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from urllib.parse import urlsplit

import httpx

from app.core.config import settings

logger = logging.getLogger("Praxis924.Research")


# ══════════════════════════════════════════════════════════════════════════════
# Transfer objects
# ══════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class SearchHit:
    """A candidate. Carries no page content — discovery returns REFERENCES so the
    result can cross a step boundary cheaply and so the URL pre-gate can reject
    candidates before anything is fetched."""
    url: str
    title: str = ""
    snippet: str = ""


@dataclass(frozen=True)
class FetchedDoc:
    """Extracted text for one URL. A payload — see the module docstring."""
    url: str
    text: str
    title: str = ""


@dataclass(frozen=True)
class LicenseInfo:
    spdx: str | None
    url: str | None = None


class ProviderError(RuntimeError):
    """A provider call failed in a way the caller may retry (network, 5xx, timeout).

    Distinct from a policy rejection: a rejected source is a NORMAL outcome that gets
    counted, while this is a fault. Conflating them would make an outage look like a
    strict licence gate."""


# ══════════════════════════════════════════════════════════════════════════════
# Interfaces
# ══════════════════════════════════════════════════════════════════════════════
class SearchProvider:
    name = "abstract"

    def search(self, query: str, *, limit: int = 8) -> list[SearchHit]:
        raise NotImplementedError


class FetchProvider:
    name = "abstract"

    def fetch(self, url: str) -> FetchedDoc:
        raise NotImplementedError


class LicenseProvider:
    name = "abstract"

    def detect(self, url: str) -> LicenseInfo | None:
        """Return the SPDX id for a source, or None when it cannot be POSITIVELY
        identified. None is not an error — `source_registry.evaluate_license` treats it
        as forbidden, which is the intended fail-safe."""
        raise NotImplementedError


def _timeout() -> httpx.Timeout:
    """Every provider call is bounded. Without this a hung request parks a checkpointed
    DBOS step, which stalls the entire research run rather than one fetch."""
    return httpx.Timeout(settings.RESEARCH_HTTP_TIMEOUT_SECONDS)


# ══════════════════════════════════════════════════════════════════════════════
# Tavily — search (Phase 1 default)
# ══════════════════════════════════════════════════════════════════════════════
class TavilySearchProvider(SearchProvider):
    """Built for RAG and reliable on official documentation, which is what this corpus
    is made of. Exa and Brave are registered alternatives (see PROVIDERS) so switching
    is a config flip."""

    name = "tavily"
    endpoint = "https://api.tavily.com/search"

    def search(self, query: str, *, limit: int = 8) -> list[SearchHit]:
        if not settings.TAVILY_API_KEY:
            raise ProviderError("TAVILY_API_KEY is not configured")
        payload = {
            "api_key": settings.TAVILY_API_KEY,
            "query": query,
            "max_results": limit,
            # We only need URLs — the pre-gate decides what is worth fetching, and the
            # fetch provider produces the text. Asking Tavily for raw content too would
            # pay for bytes we then throw away.
            "include_raw_content": False,
            "search_depth": "advanced",
        }
        try:
            with httpx.Client(timeout=_timeout()) as client:
                resp = client.post(self.endpoint, json=payload)
                resp.raise_for_status()
                data = resp.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ProviderError(f"tavily search failed: {exc}") from exc

        hits = []
        for row in (data.get("results") or []):
            url = (row.get("url") or "").strip()
            if url:
                hits.append(SearchHit(
                    url=url,
                    title=(row.get("title") or "").strip(),
                    snippet=(row.get("content") or "").strip()[:500],
                ))
        return hits


# ══════════════════════════════════════════════════════════════════════════════
# Jina AI Reader — fetch + extract (Phase 1 default)
# ══════════════════════════════════════════════════════════════════════════════
class JinaFetchProvider(FetchProvider):
    """Converts a page to clean text and strips boilerplate, which is exactly the
    precondition normalisation needs — and it avoids maintaining a scraper.

    Mozilla Readability is the registered self-hosted alternative for when the fetch
    path must not depend on a third party.
    """

    name = "jina"
    prefix = "https://r.jina.ai/"

    def fetch(self, url: str) -> FetchedDoc:
        headers = {"Accept": "text/plain"}
        # The key is optional (there is an unauthenticated tier) but raises the rate
        # limit substantially, so send it when present.
        if settings.JINA_API_KEY:
            headers["Authorization"] = f"Bearer {settings.JINA_API_KEY}"
        try:
            with httpx.Client(timeout=_timeout(), follow_redirects=True) as client:
                resp = client.get(self.prefix + url, headers=headers)
                resp.raise_for_status()
                text = resp.text
        except httpx.HTTPError as exc:
            raise ProviderError(f"jina fetch failed for {url}: {exc}") from exc
        if not (text or "").strip():
            raise ProviderError(f"jina returned empty content for {url}")
        return FetchedDoc(url=url, text=text)


# ══════════════════════════════════════════════════════════════════════════════
# GitHub — licence detection
# ══════════════════════════════════════════════════════════════════════════════
class GitHubLicenseProvider(LicenseProvider):
    """Authoritative SPDX ids from `/repos/{owner}/{repo}/license`.

    This exists because licence detection must NOT be inferred from extracted page
    text. "Cannot positively identify" is treated as forbidden, so a text-based guess
    would reject essentially every repository — a licensing-shaped failure that is
    really a detection failure.
    """

    name = "github"
    api = "https://api.github.com"

    @staticmethod
    def _owner_repo(url: str) -> tuple[str, str] | None:
        parts = urlsplit(url)
        if (parts.hostname or "").lower() not in ("github.com", "raw.githubusercontent.com"):
            return None
        segments = [p for p in parts.path.split("/") if p]
        if len(segments) < 2:
            return None
        return segments[0], segments[1]

    def detect(self, url: str) -> LicenseInfo | None:
        target = self._owner_repo(url)
        if target is None:
            return None
        owner, repo = target
        headers = {"Accept": "application/vnd.github+json"}
        if settings.GITHUB_TOKEN:
            headers["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"
        try:
            with httpx.Client(timeout=_timeout()) as client:
                resp = client.get(f"{self.api}/repos/{owner}/{repo}/license", headers=headers)
                # 404 = the repo genuinely declares no licence. That is a POLICY answer
                # ("unknown", therefore forbidden), not a fault — so it must not raise,
                # or an unlicensed repo would look like an outage and be retried.
                if resp.status_code == 404:
                    return LicenseInfo(None, None)
                resp.raise_for_status()
                data = resp.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ProviderError(f"github licence lookup failed for {owner}/{repo}: {exc}") from exc

        lic = (data.get("license") or {})
        spdx = (lic.get("spdx_id") or "").strip()
        # GitHub returns the literal string "NOASSERTION" when it detected a licence file
        # but could not identify it. normalize_spdx maps that to None (= forbidden).
        return LicenseInfo(spdx or None, (data.get("html_url") or None))


# ══════════════════════════════════════════════════════════════════════════════
# Fakes — task 4.3
# ══════════════════════════════════════════════════════════════════════════════
# The whole workflow is testable with no network at all. Not a convenience: the
# alternative is tests that hit paid third-party APIs, which makes them slow, flaky, and
# dependent on someone's quota.
@dataclass
class FakeSearchProvider(SearchProvider):
    name = "fake"
    hits: list[SearchHit] = field(default_factory=list)
    calls: list[str] = field(default_factory=list)
    fail: bool = False

    def search(self, query: str, *, limit: int = 8) -> list[SearchHit]:
        self.calls.append(query)
        if self.fail:
            raise ProviderError("fake search failure")
        return list(self.hits)[:limit]


@dataclass
class FakeFetchProvider(FetchProvider):
    name = "fake"
    docs: dict = field(default_factory=dict)     # url -> text
    calls: list[str] = field(default_factory=list)
    fail_urls: set = field(default_factory=set)

    def fetch(self, url: str) -> FetchedDoc:
        self.calls.append(url)
        if url in self.fail_urls:
            raise ProviderError(f"fake fetch failure for {url}")
        if url not in self.docs:
            raise ProviderError(f"fake has no document for {url}")
        return FetchedDoc(url=url, text=self.docs[url])


@dataclass
class FakeLicenseProvider(LicenseProvider):
    name = "fake"
    licenses: dict = field(default_factory=dict)  # url -> spdx (or None)
    calls: list[str] = field(default_factory=list)

    def detect(self, url: str) -> LicenseInfo | None:
        self.calls.append(url)
        if url not in self.licenses:
            return None
        return LicenseInfo(self.licenses[url], url)


# ══════════════════════════════════════════════════════════════════════════════
# Registry — task 4.1
# ══════════════════════════════════════════════════════════════════════════════
# Registered-but-unimplemented alternatives are listed on purpose: the swap surface
# should be VISIBLE in code rather than living in a design document, so the next person
# can see what was considered and what it would take.
_SEARCH_PROVIDERS = {"tavily": TavilySearchProvider, "fake": FakeSearchProvider}
_FETCH_PROVIDERS = {"jina": JinaFetchProvider, "fake": FakeFetchProvider}
_LICENSE_PROVIDERS = {"github": GitHubLicenseProvider, "fake": FakeLicenseProvider}

# Named, deliberately not implemented in Phase 1. Selecting one fails loudly with this
# explanation rather than silently falling back to the default — a silent fallback would
# mean an operator thinks they switched providers and did not.
_PLANNED = {
    "exa": "Exa semantic search — comparable to Tavily, better on GitHub, costs more.",
    "brave": "Brave Search — cheaper, inconsistent ranking on documentation sites.",
    "readability": "Mozilla Readability — self-hosted extraction, for when the fetch "
                   "path must not depend on a third party.",
}


class ResearchProviderRegistry:
    """Resolves the three providers from configuration. The workflow depends on this,
    never on a concrete provider class."""

    def __init__(self, *, search=None, fetch=None, license=None):
        # Explicit instances are for tests, which inject fakes. Production passes none
        # and gets whatever config selects.
        self._search = search
        self._fetch = fetch
        self._license = license

    @staticmethod
    def _resolve(table: dict, configured: str, kind: str):
        key = (configured or "").strip().lower()
        if key in table:
            return table[key]()
        if key in _PLANNED:
            raise ProviderError(
                f"{kind} provider '{key}' is registered but not implemented in Phase 1: "
                f"{_PLANNED[key]}"
            )
        raise ProviderError(
            f"unknown {kind} provider '{key}'; available: {sorted(table)}"
        )

    @property
    def search(self) -> SearchProvider:
        if self._search is None:
            self._search = self._resolve(_SEARCH_PROVIDERS, settings.SEARCH_PROVIDER, "search")
        return self._search

    @property
    def fetch(self) -> FetchProvider:
        if self._fetch is None:
            self._fetch = self._resolve(_FETCH_PROVIDERS, settings.FETCH_PROVIDER, "fetch")
        return self._fetch

    @property
    def license(self) -> LicenseProvider:
        if self._license is None:
            self._license = self._resolve(_LICENSE_PROVIDERS, settings.LICENSE_PROVIDER, "license")
        return self._license
