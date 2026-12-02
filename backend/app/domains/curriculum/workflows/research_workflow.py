# Praxis924 — durable Research Pack pipeline (DBOS workflow).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Discover -> licence gate -> version pin -> normalize -> chunk -> embed -> store, with
# every stage a checkpointed @DBOS.step. Research is slow, network-flaky and PAID, so a
# crash or restart must resume from the last completed stage instead of re-issuing search
# and fetch calls that have already been billed.
#
# ════════════════════════════════════════════════════════════════════════════
# ⚠️ THE RULE THAT SHAPES THIS FILE: steps return ids, URLs and COUNTS — never
#    fetched page payloads.
# ════════════════════════════════════════════════════════════════════════════
# DBOS persists each step's return value into its system database. Returning a fetched
# document would checkpoint megabytes per run into the same Postgres instance that holds
# learner progress and generated lessons, on a single 50 GiB root volume with no
# scheduled backups.
#
# So fetch, normalise, chunk, embed and store for ONE source all happen INSIDE one step
# (`_ingest_source_step`). The payload is created, consumed and dropped without ever
# crossing a boundary; what crosses is "source X produced N chunks, M bytes". Resume
# granularity is per-source, which is also the right granularity — re-fetching one page
# is cheap next to re-running the whole pack.
#
# Retry posture (task 4.11) is the INVERSE of the generation workflow's. There, LLM steps
# use retries_allowed=False because a retried generation call burns scarce quota. Here the
# work is network I/O whose failures are transient and cheap to repeat, so retries are
# ALLOWED — and normalisation is deterministic (no LLM anywhere in research), which is
# what makes that safe.

import logging
from datetime import datetime, timezone
from uuid import UUID

from dbos import DBOS, Queue, SetWorkflowID
from sqlalchemy import text

from app.core.dbos_instance import dbos  # noqa: F401 - ensures the DBOS singleton exists
from app.core.config import settings
from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentChunk, DataSource, DataSourceStatus, Framework, ResearchRun, ResearchRunStatus
from app.domains.curriculum.services import research_service as rs
from app.integrations.embeddings.embeddings import embedding_service
from app.domains.curriculum.services.research_providers import ProviderError, ResearchProviderRegistry

logger = logging.getLogger("Praxis924.Research")

# Concurrency 1 by default: search and fetch providers are rate limited, and a pack is
# built once per (path, version) so there is no latency pressure to parallelise.
research_queue = Queue("research_pack", concurrency=max(1, settings.GENERATION_CONCURRENCY))


# ── Provider injection seam ──────────────────────────────────────────────────
# Steps build their providers through this factory instead of constructing a registry
# inline. Two reasons, and the second one is why it exists at all:
#
#   1. DBOS serialises step arguments, so a live registry object cannot be passed INTO a
#      step. The factory is called inside the step, where the object never crosses a
#      boundary.
#   2. Without it the fakes are unreachable. An earlier version constructed
#      `ResearchProviderRegistry()` inside each step, which meant every test silently
#      resolved the REAL Tavily/Jina/GitHub providers from config — an end-to-end run
#      intended to use fakes made a live network call to r.jina.ai and quietly asserted
#      against a real documentation page instead of its fixture. Task 4.3 ("testable with
#      no network access") was not actually satisfied until this seam existed.
_provider_factory = ResearchProviderRegistry


def set_provider_factory(factory) -> None:
    """Override how steps obtain providers. Tests pass a zero-arg callable returning a
    registry built from fakes; production never calls this."""
    global _provider_factory
    _provider_factory = factory


def reset_provider_factory() -> None:
    global _provider_factory
    _provider_factory = ResearchProviderRegistry


def _advisory_lock(db, key: str) -> None:
    """Serialise pack construction across concurrent requests (transaction-scoped).

    Same pattern as `challenge_service`, which exists because two learners opening one
    lesson both called the LLM. Two admins clicking "research" is the same race with a
    bigger bill attached.
    """
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 42))"), {"key": key})


# ============================== Steps ==============================
@DBOS.step()
def _start_run_step(run_id: str, framework_id: str, pinned_version: str | None) -> dict:
    """Mark the run running and create the pack's DataSource row.

    Returns the pack id and the naming context discovery needs — ids and strings only.
    """
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        fw = db.query(Framework).filter(Framework.id == UUID(framework_id)).first()
        if not fw:
            raise ValueError(f"Framework {framework_id} not found")
        domain = getattr(fw, "domain", None)
        tech = getattr(domain, "technology", None) if domain is not None else None

        pack = DataSource(
            framework_id=fw.id,
            name=f"research:{fw.name}" + (f"@{pinned_version}" if pinned_version else ""),
            kind="research",
            status=DataSourceStatus.indexing,
            pinned_version=pinned_version,
            retrieved_at=now,
        )
        db.add(pack)
        db.flush()

        db.query(ResearchRun).filter(ResearchRun.id == UUID(run_id)).update({
            ResearchRun.status: ResearchRunStatus.running,
            ResearchRun.started_at: now,
            ResearchRun.data_source_id: pack.id,
        })
        db.commit()
        return {
            "pack_id": str(pack.id),
            "technology": tech.name if tech else "",
            "path_name": fw.name,
            # See `research_service.build_queries` — a core-language path (loops,
            # functions, control structures, ...) has no "official repository" to
            # find, and querying for one is what matched an unrelated third-party
            # GitHub project on a term collision (2026-08-18, control-structures-
            # and-functions -> python-control, a control-THEORY library). Only
            # trusted when explicitly set; NULL (unpopulated on most paths today)
            # keeps today's behavior rather than guessing.
            "path_type": getattr(fw.path_type, "value", fw.path_type) if fw.path_type else None,
        }
    finally:
        db.close()


@DBOS.step(retries_allowed=True, max_attempts=3)
def _discover_step(run_id: str, technology: str, path_name: str,
                   pinned_version: str | None, path_type: str | None = None) -> dict:
    """Search + URL pre-gate. Returns references and counts, never page content.

    `retries_allowed=True` is EXPLICIT because DBOS defaults it to False. Bare
    `@DBOS.step()` would give this network call no retries at all — the opposite of the
    intended posture, and invisible unless you know the default.
    """
    providers = _provider_factory()
    result = rs.discover(
        providers, technology=technology, path_name=path_name, version=pinned_version,
        path_type=path_type,
    )
    db = SessionLocal()
    try:
        db.query(ResearchRun).filter(ResearchRun.id == UUID(run_id)).update({
            ResearchRun.sources_discovered: result["discovered"],
            ResearchRun.pre_gate_rejected: result["pre_gate_rejected"],
        })
        db.commit()
    finally:
        db.close()
    logger.info(
        "research discover run=%s discovered=%s admitted=%s pre_gate_rejected=%s reasons=%s",
        run_id, result["discovered"], len(result["admitted"]),
        result["pre_gate_rejected"], result["reject_reasons"],
    )
    return result


@DBOS.step(retries_allowed=True, max_attempts=3)
def _ingest_source_step(pack_id: str, ref: dict, exclusions: list,
                        remaining: int, evidence_topic: str) -> dict:
    """Fetch -> licence gate -> normalise -> exclusions -> version pin -> chunk -> embed
    -> store, for ONE source.

    All of it inside a single step because the fetched document is a payload that must
    not be checkpointed (see the module docstring). The return value is counts only.

    Retries are allowed: every failure mode here is transient network I/O and there is no
    LLM call to re-bill. `ProviderError` is caught and reported as an outcome rather than
    raised, so one dead URL cannot fail a whole pack.

    ⚠️ IDEMPOTENT, and it has to be — for a reason that has nothing to do with retries.
    This step commits chunk rows partway through. If anything after that commit fails
    (or the process dies before DBOS records the step's checkpoint), the step RE-RUNS
    from the top and would insert the same chunks a second time — silently doubling the
    corpus and letting one source win retrieval twice. Deleting this source's existing
    chunks first makes a re-run converge instead of accumulate. Crash recovery alone
    would require this even with retries switched off.
    """
    providers = _provider_factory()
    url = ref["url"]
    out = {"url": url, "admitted": False, "chunks": 0, "bytes": 0,
           "fetched": 0, "fetch_failed": 0, "license_rejected": 0,
           "excluded": 0, "capped": 0, "reason": None}

    # Licence BEFORE fetch when the registry already knows it; the pre-gate has usually
    # settled this already, so this is the repository case.
    verdict = rs.resolve_license(providers, ref)
    if not verdict.admitted:
        out["license_rejected"] = 1
        out["reason"] = verdict.reason
        return out

    try:
        doc = providers.fetch.fetch(url)
        out["fetched"] = 1
    except ProviderError as exc:
        out["fetch_failed"] = 1
        out["reason"] = "fetch_failed"
        logger.warning("research fetch failed url=%s err=%s", url, exc)
        return out

    units = rs.normalize(doc, evidence_topic=evidence_topic)
    units, excluded = rs.filter_exclusions(units, exclusions)
    out["excluded"] = excluded
    units = rs.apply_version(units, ref.get("pinned_version"))
    units, capped = rs.cap_units(units, remaining=remaining)
    out["capped"] = capped
    if capped:
        # Never truncate silently: a capped pack looks identical to a thin one otherwise.
        logger.warning("research pack cap reached url=%s dropped=%s", url, capped)
    if not units:
        out["reason"] = "no_usable_units"
        return out

    db = SessionLocal()
    try:
        # Idempotency guard — see the docstring. Scoped to THIS source's url so a re-run
        # of one source never touches chunks another source already contributed.
        db.query(ContentChunk).filter(
            ContentChunk.data_source_id == UUID(pack_id),
            ContentChunk.source_url == url,
        ).delete(synchronize_session=False)
        db.commit()

        rows = []
        base_order = (
            db.query(ContentChunk)
            .filter(ContentChunk.data_source_id == UUID(pack_id))
            .count()
        )
        for i, unit in enumerate(units):
            row = ContentChunk(
                data_source_id=UUID(pack_id),
                framework_id=UUID(str(ref["framework_id"])),
                text=unit["text"],
                order_index=base_order + i,
                evidence_type=unit.get("evidence_type"),
                source_url=url,
                pinned_version=unit.get("pinned_version"),
                trust_tier=ref.get("trust_tier"),
                topic=unit.get("topic"),
                skill=unit.get("skill"),
                concept=unit.get("concept"),
            )
            db.add(row)
            rows.append(row)
        db.commit()

        # Embed after the text is safely stored, exactly as the upload path does — so a
        # failed embedding degrades to keyword-only retrieval instead of losing evidence.
        vectors = embedding_service.embed([u["text"] for u in units])
        if vectors and len(vectors) == len(rows):
            for row, vec in zip(rows, vectors):
                row.embedding = vec
                db.add(row)
            db.commit()
        else:
            logger.warning("research embeddings unavailable for %s; keyword-only", url)

        out["admitted"] = True
        out["chunks"] = len(rows)
        out["bytes"] = sum(len(u["text"]) for u in units)
        # `license` is recorded on the PACK, not per chunk — one pack, one licence story.
        out["license"] = verdict.spdx
        return out
    finally:
        db.close()


@DBOS.step()
def _finish_run_step(run_id: str, pack_id: str, totals: dict) -> None:
    """Persist counters, mark the pack ready, and emit the rollout metric line."""
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        chunks = int(totals.get("chunks", 0))
        db.query(DataSource).filter(DataSource.id == UUID(pack_id)).update({
            DataSource.status: DataSourceStatus.ready,
            DataSource.chunk_count: chunks,
            DataSource.embedded: bool(embedding_service.available),
            DataSource.license: totals.get("license"),
            DataSource.trust_tier: totals.get("trust_tier"),
        })
        db.query(ResearchRun).filter(ResearchRun.id == UUID(run_id)).update({
            ResearchRun.status: ResearchRunStatus.completed,
            ResearchRun.finished_at: now,
            ResearchRun.fetched: int(totals.get("fetched", 0)),
            ResearchRun.fetch_failed: int(totals.get("fetch_failed", 0)),
            ResearchRun.license_rejected: int(totals.get("license_rejected", 0)),
            ResearchRun.sources_admitted: int(totals.get("admitted", 0)),
            ResearchRun.chunks_stored: chunks,
            ResearchRun.stored_bytes: int(totals.get("bytes", 0)),
            ResearchRun.result_summary: (
                f"{totals.get('admitted', 0)} source(s) admitted, {chunks} chunk(s) stored."
            ),
        })
        db.commit()

        # The two signals rollout is gated on (design D15), as ONE structured line.
        # `%s` args + `extra` so each becomes a Seq property and the message stays a
        # groupable template — an f-string would make them unsearchable text.
        logger.info(
            "research_run run=%s discovered=%s pre_gate_rejected=%s fetched=%s "
            "fetch_failed=%s license_rejected=%s admitted=%s chunks=%s bytes=%s",
            run_id, totals.get("discovered", 0), totals.get("pre_gate_rejected", 0),
            totals.get("fetched", 0), totals.get("fetch_failed", 0),
            totals.get("license_rejected", 0), totals.get("admitted", 0),
            chunks, totals.get("bytes", 0),
            extra={
                "research_run_id": run_id,
                "sources_discovered": totals.get("discovered", 0),
                "pre_gate_rejected": totals.get("pre_gate_rejected", 0),
                "fetched": totals.get("fetched", 0),
                "fetch_failed": totals.get("fetch_failed", 0),
                "license_rejected": totals.get("license_rejected", 0),
                "sources_admitted": totals.get("admitted", 0),
                "chunks_stored": chunks,
                "stored_bytes": totals.get("bytes", 0),
            },
        )
    finally:
        db.close()


@DBOS.step()
def _fail_run_step(run_id: str, pack_id: str | None, error: str) -> None:
    """A failed run leaves NOTHING marked ready: the pack stays `failed`, so retrieval
    never grounds a lesson in a half-built corpus, and the run is re-runnable."""
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        if pack_id:
            db.query(DataSource).filter(DataSource.id == UUID(pack_id)).update({
                DataSource.status: DataSourceStatus.failed,
                DataSource.error: error[:1000],
            })
        db.query(ResearchRun).filter(ResearchRun.id == UUID(run_id)).update({
            ResearchRun.status: ResearchRunStatus.failed,
            ResearchRun.finished_at: now,
            ResearchRun.error: error[:1000],
        })
        db.commit()
    finally:
        db.close()


@DBOS.step()
def _mark_previous_stale_step(framework_id: str, pack_id: str,
                             pinned_version: str | None) -> int:
    """Task 4.13. A pinned-version change marks the EXISTING packs stale; it never
    appends to them.

    Appending would mix two versions in one corpus, which produces a lesson that
    contradicts itself — and nothing downstream can detect that, because both halves read
    as internally plausible prose. Stale packs are kept and down-ranked rather than
    deleted: outdated evidence still grounds a lesson better than a 200-character seed.
    """
    db = SessionLocal()
    try:
        q = db.query(DataSource).filter(
            DataSource.framework_id == UUID(framework_id),
            DataSource.kind == "research",
            DataSource.id != UUID(pack_id),
        )
        marked = q.update({DataSource.is_stale: True}, synchronize_session=False)
        db.commit()
        if marked:
            logger.info(
                "research marked %s previous pack(s) stale framework=%s new_version=%s",
                marked, framework_id, pinned_version or "-",
            )
        return marked
    finally:
        db.close()


# ============================== Workflow ==============================
@DBOS.workflow()
def research_pack_workflow(framework_id: str, run_id: str,
                           pinned_version: str | None = None,
                           exclusions: list | None = None) -> None:
    """Build one Research Pack durably. Each step is checkpointed; on restart the
    workflow resumes from the last completed step rather than re-paying for search and
    fetch calls already made."""
    pack_id = None
    try:
        ctx = _start_run_step(run_id, framework_id, pinned_version)
        pack_id = ctx["pack_id"]

        found = _discover_step(run_id, ctx["technology"], ctx["path_name"], pinned_version,
                               ctx.get("path_type"))
        refs = found["admitted"]

        totals = {
            "discovered": found["discovered"],
            "pre_gate_rejected": found["pre_gate_rejected"],
            "fetched": 0, "fetch_failed": 0, "license_rejected": 0,
            "admitted": 0, "chunks": 0, "bytes": 0,
            "license": None, "trust_tier": None,
        }
        ceiling = rs.max_chunks_per_pack()

        for ref in refs:
            remaining = ceiling - totals["chunks"]
            if remaining <= 0:
                logger.warning(
                    "research pack ceiling %s reached; %s source(s) not ingested",
                    ceiling, len(refs) - totals["admitted"],
                )
                break
            ref = {**ref, "framework_id": framework_id, "pinned_version": pinned_version}
            outcome = _ingest_source_step(
                pack_id, ref, list(exclusions or []), remaining, ctx["path_name"],
            )
            for key in ("fetched", "fetch_failed", "license_rejected"):
                totals[key] += outcome.get(key, 0)
            if outcome.get("admitted"):
                totals["admitted"] += 1
                totals["chunks"] += outcome.get("chunks", 0)
                totals["bytes"] += outcome.get("bytes", 0)
                # First admitted source sets the pack's licence/trust story. Phase 1
                # admits one source class per pack in practice; a mixed pack would need
                # per-chunk licensing, which the chunk rows already carry.
                totals["license"] = totals["license"] or outcome.get("license")
                totals["trust_tier"] = totals["trust_tier"] or ref.get("trust_tier")

        if totals["admitted"] == 0:
            # Deliberately a FAILURE, not an empty success. An empty pack marked `ready`
            # would make `framework_has_data()` answer yes while retrieval returned
            # nothing, and generation would run on an empty source instead of falling
            # back to raw_content — silently worse than having no pack at all.
            raise ProviderError(
                f"no sources admitted (discovered={totals['discovered']}, "
                f"pre_gate_rejected={totals['pre_gate_rejected']}, "
                f"license_rejected={totals['license_rejected']}, "
                f"fetch_failed={totals['fetch_failed']})"
            )

        _mark_previous_stale_step(framework_id, pack_id, pinned_version)
        _finish_run_step(run_id, pack_id, totals)
    except Exception as exc:  # noqa: BLE001 - record failure, then surface to DBOS
        logger.exception("Research pack failed for framework %s: %s", framework_id, exc)
        _fail_run_step(run_id, pack_id, str(exc))
        raise


# ============================== Enqueue ==============================
def enqueue_research_pack(db, framework, *, pinned_version: str | None = None,
                          exclusions: list | None = None) -> ResearchRun:
    """Create a queued ResearchRun and durably enqueue the workflow.

    Persist-once (task 4.12): the advisory lock plus the post-lock re-read means two
    concurrent triggers for the same (path, version) build ONE pack. The second caller
    gets the existing `ready` pack's run back and spends nothing.
    """
    _advisory_lock(db, f"research:{framework.id}:{pinned_version or '-'}")

    existing = (
        db.query(DataSource)
        .filter(
            DataSource.framework_id == framework.id,
            DataSource.kind == "research",
            DataSource.pinned_version == pinned_version,
            DataSource.status == DataSourceStatus.ready,
            DataSource.is_disabled.is_(False),
        )
        .first()
    )
    if existing:
        prior = (
            db.query(ResearchRun)
            .filter(ResearchRun.data_source_id == existing.id)
            .order_by(ResearchRun.created_at.desc())
            .first()
        )
        if prior:
            logger.info(
                "research pack already exists for framework=%s version=%s — reusing",
                framework.id, pinned_version or "-",
            )
            return prior

    run = ResearchRun(
        framework_id=framework.id,
        status=ResearchRunStatus.queued,
        pinned_version=pinned_version,
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    run_id = str(run.id)
    try:
        with SetWorkflowID(run_id):
            research_queue.enqueue(
                research_pack_workflow, str(framework.id), run_id,
                pinned_version, list(exclusions or []),
            )
    except Exception as exc:
        # Without this the run sits `queued` forever with no workflow behind it, and any
        # status guard built on it would block every retry.
        db.rollback()
        run.status = ResearchRunStatus.failed
        run.error = f"Could not enqueue research pack: {exc}"[:1000]
        db.add(run)
        db.commit()
        raise

    run.workflow_id = run_id
    db.add(run)
    db.commit()
    db.refresh(run)
    return run
