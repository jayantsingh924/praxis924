# Praxis924 — data-source ingestion, indexing, and retrieval (RAG grounding).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

import json
import re
import logging
from uuid import UUID
from typing import List

from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import SessionLocal
from app.models.content import DataSource, ContentChunk, DataSourceStatus
from app.models.user import User, UserRole
from app.services.embeddings import embedding_service
from app.services.email_service import send_datasource_processed_admin_email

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


def retrieve_chunks(db: Session, framework_id: UUID, query: str, k: int = 6) -> List[dict]:
    """Return up to k relevant chunks for a framework WITH provenance, for citations.

    Prefers vector search (semantic), falls back to keyword match, then to the first
    chunks. Each item is {"chunk": ContentChunk, "score": float|None, "method": str}
    where score is cosine similarity (0..1) for vector hits and None otherwise.
    """
    base = db.query(ContentChunk).filter(ContentChunk.framework_id == framework_id)

    # Vector search (semantic) — select the cosine distance so we can report a score.
    qvec = embedding_service.embed_one(query) if embedding_service.available else None
    if qvec is not None:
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
            return [
                {
                    "chunk": chunk,
                    "score": (max(0.0, 1.0 - float(distance)) if distance is not None else None),
                    "method": "vector",
                }
                for chunk, distance in rows
            ]

    # Keyword fallback.
    words = [w for w in re.findall(r"[A-Za-z0-9]+", (query or "").lower()) if len(w) > 2][:8]
    if words:
        conds = [ContentChunk.text.ilike(f"%{w}%") for w in words]
        rows = base.filter(or_(*conds)).limit(k).all()
        if rows:
            return [{"chunk": r, "score": None, "method": "keyword"} for r in rows]

    rows = base.order_by(ContentChunk.order_index).limit(k).all()
    return [{"chunk": r, "score": None, "method": "fallback"} for r in rows]


def retrieve(db: Session, framework_id: UUID, query: str, k: int = 6) -> List[str]:
    """Return up to k relevant chunk texts for a framework (text-only view of
    retrieve_chunks, kept for callers that don't need provenance)."""
    return [item["chunk"].text for item in retrieve_chunks(db, framework_id, query, k)]


def framework_has_data(db: Session, framework_id: UUID) -> bool:
    return (
        db.query(ContentChunk.id)
        .filter(ContentChunk.framework_id == framework_id)
        .first()
        is not None
    )


def search_lessons(db: Session, query: str, k: int = 20):
    """Full-text + semantic search across published lessons.

    1. ILIKE on title / topic / summary (always runs, instant).
    2. Vector cosine search on ContentChunks → surface lessons whose RAG corpus
       is semantically close to the query, even if the title doesn't match.
    """
    from app.models.content import ContentItem, ContentStatus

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
        .order_by(ContentItem.order_index)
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
                .order_by(ContentItem.order_index)
                .limit(k)
                .all()
            )
            results.extend(vector_hits)

    return results[:k]
