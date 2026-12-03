# Praxis924 — research pack / research run IO schemas.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# A separate module rather than more classes in `schemas/content.py`. Two reasons: research
# is its own capability with its own lifecycle, and `content.py` is large and currently
# carries another workstream's in-flight changes — adding to it here would put two
# unrelated streams in one file for no benefit.
#
# ⚠️ NOTHING here exposes a credential. `TAVILY_API_KEY` / `JINA_API_KEY` /
# `GITHUB_TOKEN` are read from configuration inside the providers and must never appear in
# a response body: these endpoints are the one place research secrets could plausibly leak,
# so the absence is deliberate and tested (`test_research_admin.py`).

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.domains.curriculum.models.content import DataSourceStatus, ResearchRunStatus


class ResearchTriggerRequest(BaseModel):
    """Trigger a pack build for one Learning Path.

    `pinned_version` is the framework version the pack is pinned to. One version per pack,
    never mixed: two versions' documentation in one corpus produces a lesson that
    contradicts itself, and nothing downstream can detect that because both halves read as
    internally plausible prose.
    """
    pinned_version: Optional[str] = Field(
        default=None, max_length=40,
        description="Framework version to pin this pack to, e.g. '0.115'.",
    )
    exclusions: List[str] = Field(
        default_factory=list,
        description=(
            "Topics reserved for SIBLING learning paths. Filtered out of the pack at "
            "build time, not just in the prompt — official docs cover neighbouring "
            "topics by nature, and a model that sees reserved material in its evidence "
            "leaks it."
        ),
    )


class ResearchPackOut(BaseModel):
    """A `DataSource` of kind `research`, with the provenance an admin needs to judge it."""
    id: UUID
    framework_id: UUID
    name: str
    status: DataSourceStatus
    chunk_count: int
    embedded: bool
    # Licensing / version provenance. Recorded per pack so withdrawing a source is one
    # row flip rather than a content migration.
    license: Optional[str] = None
    license_url: Optional[str] = None
    source_url: Optional[str] = None
    allowed_usage: Optional[str] = None
    pinned_version: Optional[str] = None
    trust_tier: Optional[int] = None
    retrieved_at: Optional[datetime] = None
    # `is_disabled` is the data-only kill switch: it removes the pack from retrieval
    # without deleting a chunk. `is_stale` means its pinned version has moved on — still
    # usable and down-ranked, because outdated evidence beats a 200-character seed.
    is_disabled: bool
    is_stale: bool
    error: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ResearchRunOut(BaseModel):
    """One pack-build attempt.

    The counters are not decoration — they are the two signals research rollout is gated
    on. Gate effectiveness (`pre_gate_rejected` / `fetch_failed` / `license_rejected` vs
    `sources_admitted`) exists because an over-filtering licence rule and a genuinely thin
    corpus look IDENTICAL from the outside; without these the feature gets written off as
    "research doesn't help" when one rejection rule is at fault. Storage footprint
    (`chunks_stored` / `stored_bytes`) exists because production Postgres shares a single
    50 GiB root volume with no scheduled backups.
    """
    id: UUID
    framework_id: UUID
    data_source_id: Optional[UUID] = None
    workflow_id: Optional[str] = None
    status: ResearchRunStatus
    pinned_version: Optional[str] = None

    sources_discovered: int
    pre_gate_rejected: int
    fetched: int
    fetch_failed: int
    license_rejected: int
    sources_admitted: int
    chunks_stored: int
    stored_bytes: int

    error: Optional[str] = None
    result_summary: Optional[str] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class FrameworkResearchOut(BaseModel):
    """Everything an admin needs about one Learning Path's research state, in one
    round-trip: which packs exist, which one generation would actually use, and how the
    most recent build went."""
    framework_id: UUID
    research_enabled: bool = Field(
        description=(
            "Whether RESEARCH_ENABLED is on. False means generation ignores every pack "
            "below and grounds exactly as it always has."
        ),
    )
    # The pack `_usable_research_pack` would pick: ready, not disabled, freshest first.
    # None means generation falls back to the dataset-or-raw_content path.
    active_pack_id: Optional[UUID] = None
    packs: List[ResearchPackOut] = []
    latest_run: Optional[ResearchRunOut] = None
