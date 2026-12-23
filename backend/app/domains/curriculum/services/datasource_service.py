# Praxis924 — data-source ingestion, indexing, and retrieval (RAG grounding).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import json
import re
import logging
from uuid import UUID
from typing import List

from sqlalchemy import or_, and_
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import SessionLocal
from app.domains.curriculum.models.content import DataSource, ContentChunk, DataSourceStatus
from app.domains.identity.models.user import User, UserRole
from app.integrations.embeddings.embeddings import embedding_service
from app.integrations.email.email_service import send_datasource_processed_admin_email
# Ranking WEIGHTS live in the registry, not here: they are reviewable policy of the same
# family as the trust tiers, and keeping them out of this module means they stay unit
# testable with no database.
from app.domains.curriculum.services.source_registry import composite_rank

logger = logging.getLogger("Praxis924.DataSource")

MAX_CHUNK_CHARS = 2000


def _entry_to_text(item) -> str:
    """Turn one dataset record into a retrievable text passage (alpaca-aware)."""
    if isinstance(item, dict):
        if "instruction" in item or "output" in item:
            parts = []
            if item.get("instruction"):
                parts.append(f"Q: {item['instruction']}")
            if item.get("input"):
                parts.append(f"Input: {item['input']}")
            if item.get("output"):
                parts.append(f"A: {item['output']}")
            return "\n".join(parts) if parts else json.dumps(item, ensure_ascii=False)
        return json.dumps(item, ensure_ascii=False)
    return str(item)


def chunk_records(data) -> List[str]:
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        list_vals = [v for v in data.values() if isinstance(v, list)]
        items = list_vals[0] if list_vals else [data]
    else:
        items = [data]
    chunks = []
    for it in items:
        t = _entry_to_text(it).strip()
        if t:
            chunks.append(t[:MAX_CHUNK_CHARS])
    return chunks


def index_data_source(data_source_id: UUID, raw_bytes: bytes) -> None:
    """Background task: parse, chunk, store, and embed a dataset."""
    db = SessionLocal()
    try:
        ds = db.query(DataSource).filter(DataSource.id == data_source_id).first()
        if not ds:
            return
        ds.status = DataSourceStatus.indexing
        ds.error = None
        db.add(ds)
        db.commit()

        try:
            data = json.loads(raw_bytes.decode("utf-8"))
        except Exception as exc:
            raise ValueError(f"Invalid JSON: {exc}")

        chunks = chunk_records(data)[: settings.MAX_INDEX_CHUNKS]
        if not chunks:
            raise ValueError("No usable records found in the dataset")

        # Store chunks first (keyword retrieval works even if embedding fails).
        rows = []
        for idx, text in enumerate(chunks):
            row = ContentChunk(
                data_source_id=ds.id,
                framework_id=ds.framework_id,
                text=text,
                order_index=idx,
            )
            db.add(row)
            rows.append(row)
        db.commit()

        # Embed (optional — graceful fallback to keyword search if unavailable).
        vectors = embedding_service.embed(chunks)
        embedded = False
        if vectors and len(vectors) == len(rows):
            for row, vec in zip(rows, vectors):
                row.embedding = vec
                db.add(row)
            db.commit()
            embedded = True
        else:
            logger.warning("Embeddings unavailable for data source %s; keyword retrieval only.", ds.id)

        ds.chunk_count = len(rows)
        ds.embedded = embedded
        ds.status = DataSourceStatus.ready
        db.add(ds)
        db.commit()
        logger.info("Indexed data source %s: %s chunks (embedded=%s)", ds.id, len(rows), embedded)
        _notify_admins_datasource_processed(db, ds, success=True, error=None)

    except Exception as exc:  # noqa: BLE001
        logger.exception("Indexing failed for data source %s: %s", data_source_id, exc)
        try:
            # Clear any pending-rollback state (e.g. a failed commit above), or the
            # recovery query throws and the source is stuck at "indexing" forever.
            db.rollback()
            ds = db.query(DataSource).filter(DataSource.id == data_source_id).first()
            if ds:
                ds.status = DataSourceStatus.failed
                ds.error = str(exc)[:1000]
                db.add(ds)
                db.commit()
                _notify_admins_datasource_processed(db, ds, success=False, error=str(exc))
        except Exception:
            db.rollback()
    finally:
        db.close()


def _notify_admins_datasource_processed(db: Session, ds: DataSource, *, success: bool, error: str | None) -> None:
    try:
        admins = db.query(User).filter(User.role == UserRole.admin, User.is_active.is_(True)).all()
        send_datasource_processed_admin_email(
            [a.email for a in admins],
            framework_id=str(ds.framework_id), name=ds.name, success=success,
            chunk_count=ds.chunk_count or 0, error=error,
        )
    except Exception:
        logger.exception("Failed to send datasource-processed admin email for %s", ds.id)


def _excluded_source_ids(db: Session, framework_id: UUID, *, allow_research: bool = True) -> list:
    """Ids of this framework's data sources that retrieval must NOT read from.

    Four cases:
      * `is_disabled` — the data-only kill switch for one pack.
      * a **research** pack that is not `ready` — i.e. half-built.
      * **every** research pack when research is not active platform-wide — which now means
        the RESOLVED state (env kill switch AND the admin's DB setting), not the env flag
        alone. Reading the flag directly here is what made this the last of five call sites
        to be fixed, because it lives in retrieval rather than in anything named "research".
      * **every** research pack when `allow_research=False`, regardless of platform state —
        see below.

    That third case makes the feature flag a REAL kill switch, and it was missing. Found by
    the 7.4 before/after run: a pack existed and was `ready`, so `framework_has_data()`
    answered yes and base retrieval read its chunks even though the research gate had
    correctly reported `enabled = False`. The stated contract — "research disabled ⇒ the
    exact existing grounding path" — was therefore violated as soon as a pack existed, and
    the Group 5 verification could not catch it because that test ran with no ready pack.
    An operator who switches the flag off to disable the feature must get the pre-research
    behaviour back, not "no NEW retrieval but the old evidence still leaks in".

    The second case is a real bug this caught, not defensive padding. The research
    workflow writes chunks incrementally, one source at a time, and only flips the pack
    to `ready` at the end. Without this filter a lesson generated while a pack was still
    indexing would be grounded in a PARTIAL corpus — and inconsistently so, because
    `_usable_research_pack` already refuses a non-ready pack while base retrieval was
    happily reading its chunks. Verification surfaced exactly that split: the research
    gate said disabled, and the source string grew anyway.

    The fourth case is the PER-LESSON sibling of the third: platform-wide "research is
    active" is necessary but not sufficient for any ONE lesson to be research-grounded — that
    also needs THIS lesson to have opted in (`use_research` + `research_state_for_framework`).
    `allow_research=False` is how a caller that has no per-lesson research context at all (the
    pre-research-era base grounding step, `_ground_source_step`/`_build_source` — used for
    every generation regardless of that lesson's own choice) stays scoped to non-research
    sources, exactly like it always has. Found 2026-08-14 during P1 test execution: with
    platform research ON and a `ready` pack present, a STANDARD (`use_research=False`)
    generation's base retrieval was pulling research-pack chunks into `lesson_citations` with
    `method="research"` — the exact "a lesson claiming a grounding it never had" failure G7/G8
    fixed at the API layer, but happening one layer deeper, at retrieval. The EXPLICIT
    per-consumer research path (`_retrieve_evidence_step`, only invoked when this lesson's own
    research state resolves active) passes `allow_research=True` (the default) and is
    unaffected — it already had legitimate per-lesson context to justify including them.

    Deliberately scoped to `kind == "research"`. Uploads also pass through
    pending → indexing → ready, so excluding every non-ready source would change upload
    behaviour too — including for any framework whose old indexing job died after writing
    chunks but before setting `ready`, which would silently drop its grounding. That is a
    separate question with a wider blast radius; this change does not touch it.

    Returns a list so the caller can skip adding any filter when it is empty. That is the
    point: with no research packs the retrieval query stays byte-for-byte the SQL it has
    always been, and existing ordering cannot drift. An unconditional filter would have to
    be *trusted* not to change tie-breaking; an absent filter cannot.
    """
    if not allow_research:
        research_unusable = DataSource.kind == "research"
    else:
        # Imported here, not at module scope: `research_control` is cheap, but this module is
        # imported by the workflow which already constructs DBOS at import time, and a cycle
        # (control -> workflow -> datasource -> control) is easy to create at module level.
        from app.domains.curriculum.services.research_control import research_state

        research_active = research_state(db).active
        research_unusable = (
            # Research inactive ⇒ no research pack is readable at all.
            (DataSource.kind == "research")
            if not research_active
            # Active ⇒ only half-built packs are excluded.
            else and_(
                DataSource.kind == "research",
                DataSource.status != DataSourceStatus.ready,
            )
        )
    rows = (
        db.query(DataSource.id)
        .filter(
            DataSource.framework_id == framework_id,
            or_(DataSource.is_disabled.is_(True), research_unusable),
        )
        .all()
    )
    return [r[0] for r in rows]


def _stale_source_ids(db: Session, framework_id: UUID) -> set:
    rows = (
        db.query(DataSource.id)
        .filter(DataSource.framework_id == framework_id, DataSource.is_stale.is_(True))
        .all()
    )
    return {r[0] for r in rows}


def _rerank(
    items: List[dict],
    *,
    stale_ids: set,
    requested_version: str | None,
    objective: str | None,
) -> List[dict]:
    """Apply the deterministic composite rank — but ONLY when at least one candidate
    carries a trust tier.

    That guard is the compatibility contract for this whole change. A framework grounded
    by an admin upload has no tiers anywhere, so this returns the list *untouched* —
    not re-sorted with equal keys, not stable-sorted, untouched. Ordering for existing
    content therefore cannot change, which is a stronger guarantee than "the sort is
    stable so it should come out the same".
    """
    if not any(i["chunk"].trust_tier is not None for i in items):
        return items

    for item in items:
        chunk = item["chunk"]
        rank = composite_rank(
            semantic=item.get("score"),
            trust_tier=chunk.trust_tier,
            chunk_version=chunk.pinned_version,
            requested_version=requested_version,
            objective=objective,
            topic=chunk.topic,
            skill=chunk.skill,
            concept=chunk.concept,
            is_stale=chunk.data_source_id in stale_ids,
        )
        item["composite_rank"] = rank
        # A chunk that came from a research pack is reported as such so the citation
        # surface cannot label a trust-ranked hit as a plain vector hit. `score` is left
        # exactly as the search produced it — raw cosine, never the blended value.
        if chunk.trust_tier is not None:
            item["method"] = "research"

    items.sort(key=lambda i: i.get("composite_rank", 0.0), reverse=True)
    return items


def retrieve_chunks(
    db: Session,
    framework_id: UUID,
    query: str,
    k: int = 6,
    *,
    evidence_types: tuple[str, ...] | None = None,
    requested_version: str | None = None,
    objective: str | None = None,
    allow_research: bool = True,
) -> List[dict]:
    """Return up to k relevant chunks for a framework WITH provenance, for citations.

    Prefers vector search (semantic), falls back to keyword match, then to the first
    chunks. Each item is {"chunk": ContentChunk, "score": float|None, "method": str}
    where score is cosine similarity (0..1) for vector hits and None otherwise.

    ⚠️ `score` ALWAYS means raw cosine similarity. When trust-aware ranking applies, the
    blended value is reported separately as `composite_rank`; overloading `score` would
    destroy the interpretability of every citation row already stored, and the two
    numbers are not comparable.

    The optional keyword arguments exist for per-consumer retrieval (the section/slot
    grounding in Group 5) and are all no-ops when omitted:
      * `evidence_types`    — bias toward e.g. ("code", "example") for a practical section
      * `requested_version` — the pinned framework version to prefer
      * `objective`         — the consumer's own intent, used as a ranking tie-breaker

    `allow_research=False` scopes retrieval to non-research sources regardless of platform
    research state — see `_excluded_source_ids`'s fourth case. The BASE grounding path
    (`_ground_source_step`/`_build_source`) has no per-lesson research context, so it must
    pass this; the per-consumer research path (`_retrieve_evidence_step`) only runs when this
    lesson has already opted in, so it keeps the default.
    """
    bind = getattr(db, "bind", None)
    is_sqlite = bind is not None and getattr(bind, "dialect", None) and bind.dialect.name == "sqlite"

    base = db.query(ContentChunk).filter(ContentChunk.framework_id == framework_id)

    # Disabled/unusable-for-this-caller packs are removed from retrieval entirely. Applied
    # only when something is actually excluded, so the common case (no research pack at all)
    # emits the identical query it always has.
    disabled_ids = _excluded_source_ids(db, framework_id, allow_research=allow_research)
    if disabled_ids:
        clean_disabled_ids = [UUID(str(d)) if not isinstance(d, UUID) else d for d in disabled_ids]
        base = base.filter(~ContentChunk.data_source_id.in_(clean_disabled_ids))

    # Evidence-type bias. A FILTER, not a boost, and only when the caller asks: a
    # Practical Example section that receives prose instead of code has been given the
    # wrong evidence, and a soft preference would still let prose win on similarity.
    if evidence_types:
        base = base.filter(ContentChunk.evidence_type.in_(list(evidence_types)))

    stale_ids = _stale_source_ids(db, framework_id)
    rerank_kwargs = {
        "stale_ids": stale_ids,
        "requested_version": requested_version,
        "objective": objective,
    }

    # Vector search (semantic) — select the cosine distance so we can report a score.
    qvec = embedding_service.embed_one(query) if embedding_service.available else None
    if qvec is not None and not is_sqlite:
        dist = ContentChunk.embedding.cosine_distance(qvec)
        rows = (
            base.filter(ContentChunk.embedding.isnot(None))
            .add_columns(dist.label("distance"))
            .order_by(dist)
            .limit(k)
            .all()
        )
        if rows:
            # add_columns makes each row a (ContentChunk, distance) tuple.
            return _rerank([
                {
                    "chunk": chunk,
                    "score": (max(0.0, 1.0 - float(distance)) if distance is not None else None),
                    "method": "vector",
                }
                for chunk, distance in rows
            ], **rerank_kwargs)

    # Keyword fallback.
    words = [w for w in re.findall(r"[A-Za-z0-9]+", (query or "").lower()) if len(w) > 2][:8]
    if words:
        conds = [ContentChunk.text.ilike(f"%{w}%") for w in words]
        rows = base.filter(or_(*conds)).limit(k).all()
        if rows:
            return _rerank(
                [{"chunk": r, "score": None, "method": "keyword"} for r in rows],
                **rerank_kwargs,
            )

    rows = base.order_by(ContentChunk.order_index).limit(k).all()
    return _rerank(
        [{"chunk": r, "score": None, "method": "fallback"} for r in rows],
        **rerank_kwargs,
    )


def retrieve(db: Session, framework_id: UUID, query: str, k: int = 6) -> List[str]:
    """Return up to k relevant chunk texts for a framework (text-only view of
    retrieve_chunks, kept for callers that don't need provenance).

    `allow_research=False`: every current caller (`_build_source`, the legacy
    revise/generate path's base grounding) has no per-lesson research context — same
    reasoning as `_ground_source_step`'s call to `retrieve_chunks` directly. This path
    doesn't even record citations, so a research-pack chunk leaking in here would be fully
    silent — worse than the DBOS workflow's version of the same bug.
    """
    return [
        item["chunk"].text
        for item in retrieve_chunks(db, framework_id, query, k, allow_research=False)
    ]


def framework_has_data(db: Session, framework_id: UUID) -> bool:
    """True when this framework has a chunk that retrieval could actually RETURN.

    Resolves the open question from the design: the answer is "any *usable* chunk", not
    "any chunk". Callers use this to decide whether to ground from the corpus at all —
    `_ground_source_step` branches straight on it — so counting chunks that retrieval
    will then filter out produces the worst outcome available: has_data says yes,
    retrieval returns nothing, and the lesson is generated from an EMPTY source instead
    of falling back to `raw_content`. Silently worse than having no dataset at all.

    Stale packs still count. Stale evidence is down-ranked, not unusable, and a lesson
    grounded in slightly outdated docs beats one grounded in a 200-character seed.
    """
    q = db.query(ContentChunk.id).filter(ContentChunk.framework_id == framework_id)
    disabled_ids = _excluded_source_ids(db, framework_id)
    if disabled_ids:
        q = q.filter(~ContentChunk.data_source_id.in_(disabled_ids))
    return q.first() is not None


def search_lessons(db: Session, query: str, k: int = 20):
    """Full-text + semantic search across published lessons.

    1. ILIKE on title / topic / summary (always runs, instant).
    2. Vector cosine search on ContentChunks → surface lessons whose RAG corpus
       is semantically close to the query, even if the title doesn't match.
    """
    from app.domains.curriculum.models.content import ContentItem, ContentStatus

    # ── text search ──────────────────────────────────────────────────────────
    text_hits = (
        db.query(ContentItem)
        .filter(
            ContentItem.status == ContentStatus.published,
            ContentItem.deleted_at.is_(None),
            or_(
                ContentItem.title.ilike(f"%{query}%"),
                ContentItem.topic.ilike(f"%{query}%"),
                ContentItem.summary.ilike(f"%{query}%"),
            ),
        )
        .order_by(ContentItem.order_index, ContentItem.slug)
        .limit(k)
        .all()
    )
    seen_ids = {item.id for item in text_hits}
    results = list(text_hits)

    # ── vector search on chunks → map back to lessons ────────────────────────
    qvec = embedding_service.embed_one(query) if embedding_service.available else None
    if qvec is not None:
        dist = ContentChunk.embedding.cosine_distance(qvec)
        chunk_rows = (
            db.query(ContentChunk)
            .filter(ContentChunk.embedding.isnot(None))
            .add_columns(dist.label("distance"))
            .order_by(dist)
            .limit(k * 3)
            .all()
        )
        if chunk_rows:
            fw_ids = list({chunk.framework_id for chunk, _ in chunk_rows})
            vector_hits = (
                db.query(ContentItem)
                .filter(
                    ContentItem.status == ContentStatus.published,
                    ContentItem.deleted_at.is_(None),
                    ContentItem.framework_id.in_(fw_ids),
                    ~ContentItem.id.in_(seen_ids) if seen_ids else True,
                )
                .order_by(ContentItem.order_index, ContentItem.slug)
                .limit(k)
                .all()
            )
            results.extend(vector_hits)

    return results[:k]
