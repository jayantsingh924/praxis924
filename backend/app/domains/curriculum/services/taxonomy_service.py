# Praxis924 — Technology/Framework/Library taxonomy classification.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Advisory-only classification behind the create-Technology form: given a name,
# decide whether it is really a top-level Technology or should nest under an
# existing one as a Framework/Library. A curated `TaxonomyEntry` table is the
# zero-LLM fast path (lookup by name + aliases); only a MISS falls back to one
# LLM call. Admin-approved answers are written back so the table self-learns and
# the same name is free next time.
#
# ISOLATION: this module MUST NOT import Technology/Framework (the catalog
# tables). It reasons only over TaxonomyEntry; the API layer maps a resolved
# parent_name back to a real Technology row. That keeps the taxonomy reference
# data decoupled from the live curriculum catalog.

import json
import logging
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.domains.curriculum.models.content import TaxonomyEntry
from app.integrations.ai.llm_service import llm_service

logger = logging.getLogger("Praxis924.Taxonomy")

_SEED_PATH = Path(__file__).resolve().parents[3] / "seed_data" / "taxonomy.json"


@dataclass
class TaxonomyResult:
    kind: str                          # "technology" | "framework" | "library"
    parent_name: Optional[str] = None  # resolved existing parent, when known
    confidence: float = 0.0            # 0-1
    reason: Optional[str] = None
    source: str = "none"               # "table" (lookup hit) | "llm" (fallback) | "none"

    def as_dict(self) -> dict:
        return asdict(self)


# ------------------------------- seeding -------------------------------
def seed_taxonomy(db: Session) -> int:
    """Idempotent two-pass seed loader (parents first, then children resolving
    `parent` by name). Returns the number of rows inserted this call (0 on a
    fully-seeded DB). Safe to run on every startup."""
    try:
        with _SEED_PATH.open(encoding="utf-8") as fh:
            payload = json.load(fh)
    except (OSError, ValueError) as exc:
        logger.warning("Taxonomy seed skipped — cannot read %s: %s", _SEED_PATH, exc)
        return 0

    entries = payload.get("entries", []) if isinstance(payload, dict) else payload
    parents = [e for e in entries if not e.get("parent")]
    children = [e for e in entries if e.get("parent")]
    inserted = 0

    def _upsert(entry: dict, parent_id) -> None:
        nonlocal inserted
        name = (entry.get("name") or "").strip()
        if not name:
            return
        exists = (
            db.query(TaxonomyEntry)
            .filter(func.lower(TaxonomyEntry.name) == name.lower())
            .first()
        )
        if exists:
            return
        db.add(TaxonomyEntry(
            name=name,
            aliases=[str(a).strip() for a in entry.get("aliases", []) if str(a).strip()],
            kind=(entry.get("kind") or "technology").strip().lower(),
            parent_id=parent_id,
            source="seed",
        ))
        inserted += 1

    # Pass 1: top-level technologies (no parent).
    for e in parents:
        _upsert(e, None)
    db.commit()

    # Pass 2: children — resolve `parent` name to the now-persisted parent row.
    for e in children:
        parent_name = (e.get("parent") or "").strip()
        parent = (
            db.query(TaxonomyEntry)
            .filter(func.lower(TaxonomyEntry.name) == parent_name.lower())
            .first()
        )
        _upsert(e, parent.id if parent else None)
    db.commit()

    if inserted:
        logger.info("Seeded %d taxonomy entries", inserted)
    return inserted


# ------------------------------ lookup ------------------------------
def _lookup(db: Session, name: str) -> Optional[TaxonomyEntry]:
    """Find an entry by exact (case-insensitive) name, else by alias. Zero LLM."""
    q = name.strip().lower()
    if not q:
        return None
    hit = (
        db.query(TaxonomyEntry)
        .filter(func.lower(TaxonomyEntry.name) == q)
        .first()
    )
    if hit:
        return hit
    # Alias scan — aliases are a small JSON list, matched case-insensitively.
    for entry in db.query(TaxonomyEntry).all():
        if any(q == str(a).strip().lower() for a in (entry.aliases or [])):
            return entry
    return None


def _parent_name(db: Session, entry: TaxonomyEntry) -> Optional[str]:
    if not entry.parent_id:
        return None
    parent = db.query(TaxonomyEntry).filter(TaxonomyEntry.id == entry.parent_id).first()
    return parent.name if parent else None


# ---------------------------- classify ----------------------------
def classify(db: Session, *, name: str, description: str = "", existing_names: Optional[list[str]] = None) -> TaxonomyResult:
    """Classify `name` as technology/framework/library. Table lookup first (zero
    LLM on a hit); LLM fallback only on a miss. A fallback `parent_name` is kept
    only if it resolves to a real TaxonomyEntry (so the API can nest under it)."""
    existing_names = existing_names or []
    hit = _lookup(db, name)
    if hit:
        return TaxonomyResult(
            kind=hit.kind,
            parent_name=_parent_name(db, hit),
            confidence=1.0,
            reason="Matched the curated taxonomy table.",
            source="table",
        )

    ai = llm_service.classify_technology(
        name=name, description=description or "", existing_names=existing_names,
    )
    if not ai:
        # No provider / hard failure — advise nothing, never block creation.
        return TaxonomyResult(kind="technology", confidence=0.0, source="none",
                              reason="No classifier available.")

    kind = str(ai.get("kind", "technology")).strip().lower()
    if kind not in {"technology", "framework", "library"}:
        kind = "technology"
    parent_name = (ai.get("parent_name") or "").strip() or None
    resolved_parent = None
    if parent_name:
        parent = _lookup(db, parent_name)
        resolved_parent = parent.name if parent else None
    return TaxonomyResult(
        kind=kind,
        parent_name=resolved_parent,
        confidence=float(ai.get("confidence") or 0.0),
        reason=(ai.get("reason") or "").strip() or None,
        source="llm",
    )


# -------------------------- write-back --------------------------
def approve(db: Session, *, name: str, kind: str, parent_name: Optional[str] = None) -> TaxonomyEntry:
    """Persist an admin-approved classification so the same name is a free lookup
    next time. Inserts (or updates an existing row's kind/parent), `source=
    "ai_approved"`. `parent_name` is resolved to an existing TaxonomyEntry."""
    name = name.strip()
    kind = kind.strip().lower()
    parent_id = None
    if parent_name:
        parent = _lookup(db, parent_name)
        parent_id = parent.id if parent else None

    existing = (
        db.query(TaxonomyEntry)
        .filter(func.lower(TaxonomyEntry.name) == name.lower())
        .first()
    )
    if existing:
        existing.kind = kind
        existing.parent_id = parent_id
        existing.source = "ai_approved"
        db.add(existing)
        db.commit()
        db.refresh(existing)
        return existing

    entry = TaxonomyEntry(name=name, aliases=[], kind=kind, parent_id=parent_id, source="ai_approved")
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
