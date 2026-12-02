# Praxis924 — lesson revision snapshots: nothing overwrites a lesson unrecorded.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Every path that rewrites a lesson's authored content calls `snapshot_lesson()` FIRST.
# That is the whole contract: an AI action may replace a lesson, but it may never make the
# previous version unrecoverable. Restoring is itself snapshotted, so an unwanted restore
# is undoable too — there is no operation in this module that loses content.
#
# Companion to `exercise_revisions` (per-exercise, for learner attempts). This one is
# per-LESSON, for authors.

from __future__ import annotations

import logging
from typing import Optional
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.domains.curriculum.models.content import ContentItem, Exercise, ExerciseType, LessonCitation, LessonRevision, LessonSection, SectionType

logger = logging.getLogger("Praxis924.LessonRevisions")

# Reasons in use today. Not an enum on purpose (see the model): a new AI action must be
# able to snapshot without a migration.
REASON_REGENERATE = "regenerate"
REASON_FILL_GAPS = "fill_gaps"
REASON_REVISE = "revise_section"
REASON_MANUAL = "manual_edit"
REASON_RESTORE = "restore"
REASON_SYNC_PULL = "sync_pull"


def serialize_citations(lesson: ContentItem) -> list:
    """The lesson's live citations as a JSON payload for a revision.

    `chunk_id` / `data_source_id` / `run_id` are kept because a revision never leaves the database
    it was taken in — unlike the canonical pool, where those UUIDs would point at rows that do not
    exist in the target. Ordered by `order_index` so a restore reproduces the Sources list exactly.
    """
    return [
        {
            "chunk_id": str(c.chunk_id) if c.chunk_id else None,
            "data_source_id": str(c.data_source_id) if c.data_source_id else None,
            "run_id": str(c.run_id) if c.run_id else None,
            "source_name": c.source_name,
            "snippet": c.snippet,
            "score": c.score,
            "composite_rank": c.composite_rank,
            "method": c.method,
            "order_index": c.order_index,
        }
        for c in sorted(lesson.citations, key=lambda x: x.order_index or 0)
    ]


def apply_citations(db: Session, lesson_id: UUID, payload: Optional[list]) -> int:
    """Replace a lesson's live citations from a revision payload. Returns the count written.

    `payload is None` (a pre-G7 revision, or one that recorded none) is a NO-OP: "not recorded" must
    never be read as "there were none", or restoring an old snapshot would erase the lesson's
    sources. An empty list IS a decision and does clear them.

    Wholesale replace matches how generation already treats citations (`_ground_source_step`
    replaces them per run), and is safe in a way exercises are not: nothing references a
    `LessonCitation` row — no learner history hangs off it.
    """
    if payload is None:
        return 0
    db.query(LessonCitation).filter(LessonCitation.lesson_id == lesson_id).delete()
    written = 0
    for c in payload:
        db.add(LessonCitation(
            lesson_id=lesson_id,
            chunk_id=UUID(c["chunk_id"]) if c.get("chunk_id") else None,
            data_source_id=UUID(c["data_source_id"]) if c.get("data_source_id") else None,
            run_id=UUID(c["run_id"]) if c.get("run_id") else None,
            source_name=c.get("source_name"),
            # NOT NULL in the DB — a payload without one would abort the whole restore.
            snippet=c.get("snippet") or "",
            score=c.get("score"),
            composite_rank=c.get("composite_rank"),
            method=c.get("method") or "vector",
            order_index=c.get("order_index") or written,
        ))
        written += 1
    return written


def _serialize(lesson: ContentItem) -> tuple[list, list, int]:
    sections = [
        {
            "section_type": s.section_type.value if hasattr(s.section_type, "value") else str(s.section_type),
            "content": s.content,
            "score": s.score,
            "rounds": s.rounds,
            "order_index": s.order_index,
        }
        for s in sorted(lesson.sections, key=lambda x: x.order_index)
    ]
    exercises = [
        {
            "slot_key": e.slot_key,
            "exercise_type": e.exercise_type.value if hasattr(e.exercise_type, "value") else str(e.exercise_type),
            "question": e.question,
            "options": e.options,
            "answer": e.answer,
            "solution": e.solution,
            "objective": e.objective,
            "order_index": e.order_index,
        }
        for e in sorted(lesson.exercises, key=lambda x: x.order_index)
    ]
    chars = sum(len(s["content"] or "") for s in sections)
    return sections, exercises, chars


def snapshot_lesson(
    db: Session, lesson_id: UUID | str, *, reason: str,
    actor_id: Optional[UUID] = None, note: Optional[str] = None,
) -> Optional[LessonRevision]:
    """Record the lesson's CURRENT content, then return the new revision.

    Call this immediately before overwriting anything. Never raises into the caller's
    critical path: a snapshot failure must not abort a generation the author asked for —
    it is logged loudly instead. (An empty lesson is skipped; there is nothing to lose.)
    """
    try:
        lid = UUID(str(lesson_id))
        lesson = db.query(ContentItem).filter(ContentItem.id == lid).first()
        if lesson is None:
            return None
        sections, exercises, chars = _serialize(lesson)
        if not sections and not exercises:
            return None  # nothing authored yet — the first generation is not an overwrite
        # Sources are part of what is being overwritten, so they belong in the same snapshot;
        # otherwise a restore puts old prose back under new citations.
        citations = serialize_citations(lesson)

        # Next number under the lesson's own row; the unique constraint is the real guard
        # against two concurrent snapshots claiming the same number.
        current_max = (
            db.query(func.max(LessonRevision.revision_number))
            .filter(LessonRevision.lesson_id == lid)
            .scalar()
        ) or 0
        rev = LessonRevision(
            lesson_id=lid,
            revision_number=current_max + 1,
            reason=reason,
            note=note,
            actor_id=actor_id,
            lesson_status=getattr(lesson.status, "value", None) or (str(lesson.status) if lesson.status else None),
            generation_status=getattr(lesson.generation_status, "value", None)
            or (str(lesson.generation_status) if lesson.generation_status else None),
            sections=sections,
            exercises=exercises,
            citations=citations,
            section_count=len(sections),
            exercise_count=len(exercises),
            citation_count=len(citations),
            content_chars=chars,
        )
        db.add(rev)
        db.flush()
        return rev
    except Exception:  # noqa: BLE001 — never block the author's action on history
        logger.exception("Lesson snapshot failed for %s (reason=%s)", lesson_id, reason)
        db.rollback()
        return None


def list_revisions(db: Session, lesson_id: UUID | str, limit: int = 50) -> list[LessonRevision]:
    """Newest first. Payloads are included by the schema only on the detail read —
    the list is rendered from the cheap counts."""
    return (
        db.query(LessonRevision)
        .filter(LessonRevision.lesson_id == UUID(str(lesson_id)))
        .order_by(LessonRevision.revision_number.desc())
        .limit(limit)
        .all()
    )


def restore_revision(
    db: Session, lesson_id: UUID | str, revision_id: UUID | str, *,
    actor_id: Optional[UUID] = None, restore_status: bool = False,
) -> dict:
    """Put a revision's content back, after snapshotting what is there now.

    Exercises are UPSERTED by slot_key — the same rule that keeps learner attempts
    attached across regeneration (ADR-0010). Sections have no learner-facing identity,
    so they are replaced wholesale; the outgoing set is already in the snapshot taken
    one line earlier.
    """
    lid = UUID(str(lesson_id))
    rev = (
        db.query(LessonRevision)
        .filter(LessonRevision.id == UUID(str(revision_id)), LessonRevision.lesson_id == lid)
        .first()
    )
    if rev is None:
        raise ValueError("revision not found for this lesson")

    lesson = db.query(ContentItem).filter(ContentItem.id == lid).first()
    if lesson is None:
        raise ValueError("lesson not found")

    # The restore is itself undoable.
    snapshot_lesson(
        db, lid, reason=REASON_RESTORE, actor_id=actor_id,
        note=f"before restoring v{rev.revision_number}",
    )

    db.query(LessonSection).filter(LessonSection.lesson_id == lid).delete()
    for s in rev.sections or []:
        db.add(LessonSection(
            lesson_id=lid,
            section_type=SectionType(s["section_type"]),
            content=s.get("content"),
            score=s.get("score"),
            rounds=s.get("rounds") or 0,
            order_index=s.get("order_index") or 0,
        ))

    by_slot = {e.slot_key: e for e in lesson.exercises if e.slot_key}
    restored_ex = 0
    for e in rev.exercises or []:
        slot = e.get("slot_key")
        row = by_slot.get(slot) if slot else None
        if row is None:
            row = Exercise(
                lesson_id=lid,
                slot_key=slot,
                exercise_type=ExerciseType(e["exercise_type"]),
            )
            db.add(row)
        row.question = e.get("question")
        row.options = e.get("options")
        row.answer = e.get("answer")
        row.solution = e.get("solution")
        row.objective = e.get("objective")
        row.order_index = e.get("order_index") or 0
        restored_ex += 1

    # Sources move with the prose they describe (G7). `None` = the revision recorded none, so the
    # live citations are left exactly as they are — see `apply_citations`.
    restored_cit = apply_citations(db, lid, rev.citations)

    if restore_status and rev.lesson_status:
        from app.domains.curriculum.models.content import ContentStatus
        lesson.status = ContentStatus(rev.lesson_status)

    db.commit()
    return {
        "restored_revision": rev.revision_number,
        "sections": len(rev.sections or []),
        "exercises": restored_ex,
        "citations": restored_cit,
        "status_restored": bool(restore_status and rev.lesson_status),
    }


# ---------------------------------------------------------------------------
# Draft-first generation
#
# Architecture rule (owner, 2026-08-06):
#   "AI can never overwrite published work. AI only proposes changes.
#    Authors publish them."
#
# So when a lesson is PUBLISHED, generation writes its output into a draft
# revision instead of the live sections/exercises. Learners keep reading the
# approved version until an author publishes the draft. An unpublished lesson
# has no audience, so generation writes straight through — a draft there would
# be ceremony without a reader.
# ---------------------------------------------------------------------------

REASON_AI_DRAFT = "ai_draft"


def lesson_is_published(db: Session, lesson_id: UUID | str) -> bool:
    lesson = db.query(ContentItem).filter(ContentItem.id == UUID(str(lesson_id))).first()
    if lesson is None:
        return False
    return (getattr(lesson.status, "value", None) or str(lesson.status)) == "published"


def save_draft(
    db: Session, lesson_id: UUID | str, *, sections: list, exercises: Optional[list] = None,
    citations: Optional[list] = None,
    reason: str = REASON_AI_DRAFT, note: Optional[str] = None, actor_id: Optional[UUID] = None,
) -> Optional[LessonRevision]:
    """Store PROPOSED content without touching anything learners can see.

    Only one open draft per lesson: a second generation replaces the first, because
    two competing proposals give an author a merge problem they never asked for. The
    replaced draft is deleted, not archived — it was never live, so nothing is lost
    that history is supposed to protect.

    Sections, exercises and citations arrive from THREE separate DBOS steps, so each call
    carries forward whatever it was not given (see `carried_*` below). Omitting a payload means
    "I have nothing new to say about this", never "clear it" — a step that only has sections must
    not drop the citations a previous step already proposed.
    """
    lid = UUID(str(lesson_id))
    lesson = db.query(ContentItem).filter(ContentItem.id == lid).first()
    if lesson is None:
        return None

    existing = (
        db.query(LessonRevision)
        .filter(LessonRevision.lesson_id == lid, LessonRevision.is_draft.is_(True))
        .all()
    )
    # Carry the payloads of the draft being replaced that this call does not supply
    # (the workflow persists sections, exercises and citations in separate steps).
    carried = None
    carried_citations = None
    for row in existing:
        if exercises is None and row.exercises:
            carried = row.exercises
        if citations is None and row.citations is not None:
            carried_citations = row.citations
        # Every draft deletion is logged. A draft vanishing without one of these lines
        # means something outside this module removed it — and an author losing a
        # proposal silently is the exact class of bug this whole module exists to end.
        logger.info("Replacing draft v%s on lesson %s (superseded by a new generation)",
                    row.revision_number, lid)
        db.delete(row)
    if existing:
        db.flush()

    payload_exercises = exercises if exercises is not None else (carried or [])
    # Stays None when nothing proposed citations — so publishing a draft that never had any
    # leaves the live Sources list untouched rather than clearing it (`apply_citations`).
    payload_citations = citations if citations is not None else carried_citations
    current_max = (
        db.query(func.max(LessonRevision.revision_number))
        .filter(LessonRevision.lesson_id == lid)
        .scalar()
    ) or 0
    draft = LessonRevision(
        lesson_id=lid,
        revision_number=current_max + 1,
        reason=reason,
        note=note,
        actor_id=actor_id,
        is_draft=True,
        lesson_status=getattr(lesson.status, "value", None) or (str(lesson.status) if lesson.status else None),
        generation_status=getattr(lesson.generation_status, "value", None)
        or (str(lesson.generation_status) if lesson.generation_status else None),
        sections=sections,
        exercises=payload_exercises,
        citations=payload_citations,
        section_count=len(sections),
        exercise_count=len(payload_exercises),
        citation_count=len(payload_citations) if payload_citations is not None else None,
        content_chars=sum(len((s.get("content") or "")) for s in sections),
    )
    db.add(draft)
    db.commit()
    logger.info("Saved AI draft v%s for lesson %s (%s sections, %s citations)",
                draft.revision_number, lid, len(sections),
                len(payload_citations) if payload_citations is not None else "—")
    return draft


def get_open_draft(db: Session, lesson_id: UUID | str) -> Optional[LessonRevision]:
    return (
        db.query(LessonRevision)
        .filter(LessonRevision.lesson_id == UUID(str(lesson_id)), LessonRevision.is_draft.is_(True))
        .order_by(LessonRevision.revision_number.desc())
        .first()
    )


def publish_draft(
    db: Session, lesson_id: UUID | str, revision_id: UUID | str, *, actor_id: Optional[UUID] = None,
) -> dict:
    """Apply a draft to the live lesson — the author's deliberate act.

    Reuses `restore_revision`, so publishing a draft snapshots the live content first
    and upserts exercises by slot_key exactly like a restore. The draft row stops
    being a draft afterwards: it is now history, because it IS what went live.
    """
    lid = UUID(str(lesson_id))
    rid = UUID(str(revision_id))
    draft = (
        db.query(LessonRevision)
        .filter(LessonRevision.id == rid, LessonRevision.lesson_id == lid, LessonRevision.is_draft.is_(True))
        .first()
    )
    if draft is None:
        raise ValueError("no such draft for this lesson")
    result = restore_revision(db, lid, rid, actor_id=actor_id)
    draft.is_draft = False
    draft.note = (draft.note or "") + " · published by author"
    db.commit()
    result["published_draft"] = draft.revision_number
    return result


def discard_draft(db: Session, lesson_id: UUID | str, revision_id: UUID | str) -> bool:
    """Throw a proposal away. Deleting is correct here: a draft was never live, so it
    is not history — keeping rejected AI output would only clutter the timeline."""
    row = (
        db.query(LessonRevision)
        .filter(
            LessonRevision.id == UUID(str(revision_id)),
            LessonRevision.lesson_id == UUID(str(lesson_id)),
            LessonRevision.is_draft.is_(True),
        )
        .first()
    )
    if row is None:
        return False
    logger.info("Discarding draft v%s on lesson %s (author action)", row.revision_number, lesson_id)
    db.delete(row)
    db.commit()
    return True
