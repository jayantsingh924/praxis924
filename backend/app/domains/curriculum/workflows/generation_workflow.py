# Praxis924 — durable lesson-generation pipeline (DBOS workflow).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The whole generation pipeline runs as a DBOS durable workflow:
#   - Each LLM call and DB write is a @DBOS.step (checkpointed to Postgres).
#   - If the process crashes/restarts mid-run, DBOS.launch() resumes the workflow
#     from the last completed step — no orphaned "generating" lessons.
#   - A GenerationRun row tracks the lifecycle (queued -> generating -> generated/failed)
#     for admin/learner visibility, correlated to the DBOS workflow id.

import json
import logging
from datetime import datetime, timezone
from uuid import UUID

from dbos import DBOS, Queue, SetWorkflowID

from app.core.dbos_instance import dbos  # noqa: F401 - ensures the DBOS singleton is constructed
from app.core.database import SessionLocal
from sqlalchemy import func

from app.domains.curriculum.models.content import ContentItem, LessonSection, Exercise, GenerationRun, LessonCitation, SectionType, ExerciseType, GenerationStatus, GenerationRunStatus, DataSource, DataSourceStatus
from app.integrations.ai.llm_service import llm_service
from app.integrations.observability import tracing
from app.domains.curriculum.services.datasource_service import retrieve_chunks, framework_has_data
from app.domains.curriculum.services.content_generation import SECTION_PLAN, SCORE_THRESHOLD, MAX_IMPROVE_ROUNDS, MAX_SOURCE_CHARS, LLMUnavailableError, ExerciseCardinalityError, _build_source, is_valid_exercise_item, _parse_exclusions
from app.domains.curriculum.services.exercise_planner import exercise_planner, CODE_GROUNDED_ANGLES
from app.domains.curriculum.services.exercise_validators import is_clean_exercise_item, validate_exercise_item, is_anchored_exercise_item, validate_question_anchoring, evidence_anchor_candidates, find_reference_defect, extract_lesson_code_blocks, references_uncontained_code
from app.domains.curriculum.services.exercise_revisions import get_or_create_revision
from app.domains.curriculum.services.lesson_revisions import snapshot_lesson, save_draft, lesson_is_published, REASON_REGENERATE, REASON_FILL_GAPS, REASON_REVISE
from app.domains.curriculum.services.visual_preservation import preserve_visuals, describe_visuals
from app.domains.curriculum.services.research_control import research_state
from app.domains.curriculum.services.presentation_order import allocate_presentation_order
from app.domains.curriculum.services.lesson_review import compute_review
from app.domains.learning.repositories.review_repository import review_repository
from app.domains.identity.models.user import User, UserRole
from app.integrations.email.email_service import send_generation_failed_admin_email

logger = logging.getLogger("Praxis924.Generation")

# Concurrency is configured at launch time; default 1 keeps LLM rate-limit pressure low.
from app.core.config import settings
generation_queue = Queue("lesson_generation", concurrency=max(1, settings.GENERATION_CONCURRENCY))


# ============================== Steps ==============================
@DBOS.step()
def _start_run_step(content_id: str, run_id: str) -> None:
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        db.query(GenerationRun).filter(GenerationRun.id == UUID(run_id)).update(
            {GenerationRun.status: GenerationRunStatus.generating, GenerationRun.started_at: now}
        )
        db.query(ContentItem).filter(ContentItem.id == UUID(content_id)).update(
            {ContentItem.generation_status: GenerationStatus.generating, ContentItem.generation_error: None}
        )
        db.commit()
    finally:
        db.close()


def _usable_research_pack(db, framework_id):
    """The framework's research pack, if one can actually ground a lesson.

    "Usable" excludes disabled packs (the data-only kill switch) and anything not yet
    `ready` — a half-built pack must never ground a lesson. Stale packs ARE returned:
    outdated evidence still beats a 200-character seed, and the run records the staleness
    so a lesson generated from it is diagnosable. Fresh is preferred when both exist.
    """
    return (
        db.query(DataSource)
        .filter(
            DataSource.framework_id == framework_id,
            DataSource.kind == "research",
            DataSource.status == DataSourceStatus.ready,
            DataSource.is_disabled.is_(False),
        )
        .order_by(DataSource.is_stale.asc(), DataSource.retrieved_at.desc().nullslast())
        .first()
    )


# Evidence bias per section (design D2 / task 5.3). Practical Example needs runnable
# code; asking for it explicitly is what makes per-consumer retrieval worth doing at all,
# because a soft preference would still let prose win on cosine similarity alone.
_SECTION_EVIDENCE_BIAS = {
    "Practical Example": ("code", "example"),
    "Key Points / Rules / Principles": ("best_practice", "warning", "fact"),
}


# Human-readable labels for the evidence types Phase 1's normaliser assigns. The label is
# what turns an implicit instruction ("use the code from the source") into an explicit
# structure the model can act on.
_EVIDENCE_LABELS = {
    "code": "CODE",
    "example": "EXAMPLE",
    "api": "API",
    "warning": "WARNING",
    "best_practice": "BEST PRACTICE",
    "fact": "FACT",
    "reference": "REFERENCE",
}


def _assemble_evidence(units: list) -> str:
    """Render evidence units as labelled, bounded blocks, capped at MAX_SOURCE_CHARS.

    The cap counts the LABELS too (task 2.3). Labelling must not become a back door to a
    bigger prompt: the source is re-sent in every section and exercise prompt — roughly
    40-50 LLM calls per lesson — so 3000 chars is a contract, not a knob.

    A unit with no type (an admin-uploaded dataset chunk has none) renders as plain text
    with no label, so the upload path is unaffected.

    Units are dropped whole rather than truncated mid-block: half a code sample is worse
    than no code sample, because the model will complete it from memory.
    """
    SEPARATOR = "\n\n"
    parts, total = [], 0
    for unit in units:
        text = (unit.get("text") or "").strip()
        if not text:
            continue
        label = _EVIDENCE_LABELS.get(unit.get("type") or "")
        block = ("[%s]\n%s" % (label, text)) if label else text
        addition = len(block) + (len(SEPARATOR) if parts else 0)
        if total + addition > MAX_SOURCE_CHARS:
            break
        parts.append(block)
        total += addition
    return SEPARATOR.join(parts)


@DBOS.step(retries_allowed=True, max_attempts=2)
def _retrieve_evidence_step(content_id: str, framework_id: str, query: str,
                            objective: str, evidence_types: list,
                            pinned_version: str | None) -> dict:
    """Retrieve evidence for ONE consumer — a section or an exercise slot.

    Returns the capped source string plus lightweight citation metadata. Both are small,
    so this is safe to checkpoint; the chunk ROWS never cross the boundary, only their
    ids and snippets.

    Fails soft: any error returns an empty source, and the caller then uses the lesson's
    base source. Research is an enhancement, so a retrieval bug must degrade grounding,
    never fail a lesson.
    """
    db = SessionLocal()
    try:
        hits = retrieve_chunks(
            db, UUID(framework_id), query, k=6,
            evidence_types=tuple(evidence_types) if evidence_types else None,
            requested_version=pinned_version,
            objective=objective or None,
        )
        # An evidence-type filter can legitimately match nothing (a page with no code
        # blocks). Retry once without the filter rather than handing the consumer an
        # empty source — biased retrieval is a preference, not a requirement.
        if not hits and evidence_types:
            hits = retrieve_chunks(
                db, UUID(framework_id), query, k=6,
                requested_version=pinned_version, objective=objective or None,
            )
        if not hits:
            return {"source": "", "citations": []}

        # Typed units, not a joined blob (Phase 2 D2). The type is already computed and
        # stored — Phase 1's normaliser classifies every unit — and the old
        # `"\n\n---\n\n".join(...)` threw it away at the last step before the model saw it.
        # The model was being asked to "use the code from the source" while receiving a
        # string in which nothing was marked as code.
        units = [
            {"type": (h["chunk"].evidence_type or ""), "text": (h["chunk"].text or "")}
            for h in hits
        ]
        source = _assemble_evidence(units)
        citations = [
            {
                "chunk_id": str(h["chunk"].id),
                "data_source_id": (str(h["chunk"].data_source_id)
                                   if h["chunk"].data_source_id else None),
                "source_name": (h["chunk"].data_source.name
                                if h["chunk"].data_source else None),
                "snippet": h["chunk"].text,
                "score": h.get("score"),
                "composite_rank": h.get("composite_rank"),
                "method": h.get("method", "fallback"),
            }
            for h in hits
        ]
        return {"source": source, "citations": citations}
    except Exception as exc:  # noqa: BLE001 - degrade, never fail the lesson
        logger.warning(
            "Per-consumer retrieval failed for lesson %s (falling back to the lesson "
            "source): %s", content_id, exc,
        )
        return {"source": "", "citations": []}
    finally:
        db.close()


@DBOS.step()
def _append_citations_step(content_id: str, run_id: str, citations: list) -> int:
    """Append the union of per-consumer citations, de-duplicated by chunk.

    `_ground_source_step` replaces citations wholesale; this only ADDS, so the final set
    is the union of everything that actually grounded the run rather than just the
    lesson-level retrieval. De-duplication is by chunk_id because several sections
    legitimately retrieve the same chunk, and one citation per chunk is what a learner
    should see.
    """
    if not citations:
        return 0
    db = SessionLocal()
    try:
        lid = UUID(content_id)

        # DRAFT-FIRST APPLIES TO SOURCES TOO (G7, 2026-08-13). Sections and exercises already
        # honoured it; citations did not, and they are LEARNER-FACING
        # (`ContentLearnerOut.citations`). So on a published lesson this used to attribute
        # research documentation to prose the learner could not yet read, and flip
        # `/provenance` to RESEARCH GROUNDED while the research text sat in a draft.
        if lesson_is_published(db, lid):
            proposed = _draft_citations(db, lid, run_id, citations)
            save_draft(db, lid, sections=(_open_draft_sections(db, lid) or []),
                       citations=proposed, note="generated by AI — not published")
            return len(proposed)

        existing = {
            str(c[0]) for c in
            db.query(LessonCitation.chunk_id).filter(LessonCitation.lesson_id == lid).all()
            if c[0] is not None
        }
        next_order = (
            db.query(func.coalesce(func.max(LessonCitation.order_index), -1))
            .filter(LessonCitation.lesson_id == lid)
            .scalar()
        ) + 1
        added = 0
        for cit in citations:
            if cit["chunk_id"] in existing:
                continue
            existing.add(cit["chunk_id"])
            db.add(LessonCitation(
                lesson_id=lid,
                run_id=UUID(run_id),
                chunk_id=UUID(cit["chunk_id"]),
                data_source_id=(UUID(cit["data_source_id"])
                                if cit.get("data_source_id") else None),
                source_name=cit.get("source_name"),
                snippet=cit["snippet"],
                score=cit.get("score"),
                composite_rank=cit.get("composite_rank"),
                method=cit.get("method", "fallback"),
                order_index=next_order + added,
            ))
            added += 1
        db.commit()
        return added
    finally:
        db.close()


@DBOS.step()
def _ground_source_step(content_id: str, run_id: str) -> dict:
    """Load the lesson, assemble grounded source material from the framework's dataset,
    and persist the retrieved chunks as LessonCitation rows (source references).

    Idempotent: citations for the lesson are replaced wholesale, so a regenerated or
    crash-recovered run leaves exactly one set of citations.
    """
    db = SessionLocal()
    try:
        lesson = db.query(ContentItem).filter(ContentItem.id == UUID(content_id)).first()
        if not lesson:
            raise ValueError(f"Lesson {content_id} not found")
        # Refuse soft-deleted lessons here, at the first (LLM-free) step. Bulk enqueue
        # once claimed 23 soft-deleted rows; this fails those runs before a single token
        # is spent rather than generating sections for content that will never be shown.
        if lesson.deleted_at is not None:
            raise ValueError(f"Lesson {content_id} is soft-deleted; skipping generation")
        title = lesson.title
        topic = lesson.topic or ""
        lid = lesson.id
        source = ""
        retrieved = []
        if framework_has_data(db, lesson.framework_id):
            query = f"{title} {topic}".strip()
            # allow_research=False: this base retrieval runs for EVERY lesson regardless of
            # its own use_research choice, so it must never pull research-pack chunks — that
            # is exclusively the per-consumer path's job, a few lines below (`research.get
            # ("enabled")` + `_retrieve_evidence_step`), which resolves THIS lesson's own
            # research state before ever touching a research chunk. Without this, platform
            # research being ON plus a ready pack silently research-grounded every standard
            # (use_research=False) generation in the framework — found 2026-08-14, P1 pass.
            retrieved = retrieve_chunks(db, lesson.framework_id, query, k=6, allow_research=False)
            if retrieved:
                source = "\n\n---\n\n".join(item["chunk"].text for item in retrieved)
                logger.info("Lesson %s grounded with %s retrieved chunks", content_id, len(retrieved))
        if not source:
            source = lesson.raw_content or ""
        source = source[:MAX_SOURCE_CHARS]
        level = getattr(lesson.level, "value", lesson.level) or "basic"
        # Reserved-topic exclusions travel as an explicit list, NOT as source text.
        # They live in raw_content, but source is capped and — for dataset-grounded
        # lessons — REPLACED by retrieved chunks, so relying on the model reading them
        # out of source is fragile. Parse them here and pass them as a hard directive.
        exclusions = _parse_exclusions(lesson.raw_content or "")

        # This lesson's citations for the run. DRAFT-FIRST APPLIES HERE TOO (G7): on a published
        # lesson the live Sources list belongs to the live prose, so it is neither cleared nor
        # rewritten — the proposal goes onto the draft and only `publish_draft` makes it live.
        run_citations = [
            {
                "chunk_id": str(item["chunk"].id),
                "data_source_id": (str(item["chunk"].data_source_id)
                                   if item["chunk"].data_source_id else None),
                "source_name": (item["chunk"].data_source.name
                                if item["chunk"].data_source else None),
                "snippet": item["chunk"].text,
                "score": item.get("score"),
                "composite_rank": item.get("composite_rank"),
                "method": item.get("method", "fallback"),
            }
            for item in retrieved
        ]
        if lesson_is_published(db, lid):
            if run_citations:
                save_draft(db, lid, sections=(_open_draft_sections(db, lid) or []),
                           citations=_draft_citations(db, lid, run_id, run_citations),
                           note="generated by AI — not published")
        else:
            db.query(LessonCitation).filter(LessonCitation.lesson_id == lid).delete()
            for order, item in enumerate(retrieved):
                chunk = item["chunk"]
                source_name = chunk.data_source.name if chunk.data_source else None
                db.add(LessonCitation(
                    lesson_id=lid,
                    run_id=UUID(run_id),
                    chunk_id=chunk.id,
                    data_source_id=chunk.data_source_id,
                    source_name=source_name,
                    snippet=chunk.text,
                    score=item.get("score"),
                    composite_rank=item.get("composite_rank"),
                    method=item.get("method", "fallback"),
                    order_index=order,
                ))
        # Counted for the run either way: it records what grounded the generation, which happened
        # regardless of where the citations landed.
        db.query(GenerationRun).filter(GenerationRun.id == UUID(run_id)).update(
            {GenerationRun.chunks_used: len(retrieved)}
        )
        db.commit()

        # ── Research context (additive; everything above is unchanged) ──────
        # The gate is deliberately narrow: RESEARCH_ENABLED **and** a usable pack for
        # this framework. Nothing else. When either is false this dict says `enabled:
        # False` and every consumer below falls back to `source` — the exact string the
        # step has always returned — so the existing grounding path is preserved
        # byte-for-byte rather than "preserved by a code path that looks equivalent".
        #
        # Lesson type/level gating deliberately does NOT live here. That question is
        # "is this lesson worth SPENDING research budget on", which belongs to pack
        # construction (Group 4/6). Once a pack exists, USING it is free, so gating
        # reads here would only mean paying for evidence and then ignoring it.
        #
        # The per-lesson opt-out joins that gate as a third condition and NOTHING else
        # changes: an opted-out lesson takes the same `enabled: False` branch a lesson on
        # an unresearched path already takes, so it reuses a fallback that is tested in
        # both directions rather than introducing a second ungrounded code path.
        # `is False` is exact on purpose — NULL means "never specified", which must keep
        # resolving a pack (see ContentItem.use_research).
        opted_out = lesson.use_research is False
        research = {"enabled": False, "framework_id": str(lesson.framework_id),
                    "pinned_version": None, "stale": False}
        if opted_out:
            logger.info(
                "Lesson %s opted out of research grounding; using standard grounding",
                content_id,
            )
        # The platform decision comes from the resolver, NOT from `settings.RESEARCH_ENABLED`
        # directly — the env flag is now only an operator kill switch and the admin's DB switch
        # is the product control. Resolved ONCE here, per run: this must never move inside the
        # per-section or per-slot loops (~40-50 calls per lesson) for a value that cannot
        # meaningfully change mid-lesson.
        platform = research_state(db)
        if platform.active and not opted_out:
            pack = _usable_research_pack(db, lesson.framework_id)
            if pack is not None:
                research = {
                    "enabled": True,
                    "framework_id": str(lesson.framework_id),
                    "pinned_version": pack.pinned_version,
                    "stale": bool(pack.is_stale),
                }
                logger.info(
                    "Lesson %s will use research pack %s (version=%s stale=%s)",
                    content_id, pack.id, pack.pinned_version or "-", pack.is_stale,
                )
        elif not opted_out:
            # Log WHY, not just that it did not happen. "research not used" with no reason is
            # the state that got read as a broken feature for a whole debugging session.
            logger.info("Lesson %s using standard grounding: research inactive (%s)",
                        content_id, platform.reason)

        return {"title": title, "topic": topic, "source": source, "level": level,
                "exclusions": exclusions, "research": research}
    finally:
        db.close()


@DBOS.step(retries_allowed=False)
def _existing_visuals_step(content_id: str) -> dict:
    """`{section_type: [{kind, anchor, gist}]}` for the lesson's CURRENT sections.

    Teaching Connection (2026-08-26): the generate pass must know which hand-authored
    visuals a section already has, so its prose introduces and interprets them instead
    of ignoring a diagram `preserve_visuals()` will splice back in afterwards.

    Returns METADATA only (kind + anchor + a <=120-char gist), never the block bodies —
    DBOS checkpoints step returns into Postgres, and the actual `visual:` payloads stay
    authoritative in the section rows where they already live.
    """
    db = SessionLocal()
    try:
        rows = db.query(LessonSection).filter(LessonSection.lesson_id == UUID(content_id)).all()
        return {r.section_type.value: describe_visuals(r.content) for r in rows}
    finally:
        db.close()


@DBOS.step(retries_allowed=False)
def _gen_section_step(label: str, instructions: str, title: str, topic: str, source: str, level: str = "basic",
                       previously_written: str = "", exclusions: list | None = None,
                       pinned_version: str | None = None, evidence_grounded: bool = False,
                       existing_visuals: list | None = None) -> str:
    # `pinned_version` defaults to None, so a seed-grounded call renders no version block
    # and the prompt stays byte-identical to its pre-Phase-2 form.
    content = llm_service.generate_section(
        section_label=label, instructions=instructions, title=title, topic=topic, source=source, level=level,
        previously_written=previously_written, exclusions=exclusions, pinned_version=pinned_version,
        evidence_grounded=evidence_grounded, existing_visuals=existing_visuals,
    )
    if content is None:
        raise LLMUnavailableError(f"LLM unavailable generating section '{label}'")
    return content


@DBOS.step(retries_allowed=False)
def _score_section_step(label: str, content: str, title: str = "", level: str = "basic") -> int:
    return llm_service.score_section(section_label=label, content=content, title=title, level=level)


@DBOS.step(retries_allowed=False)
def _improve_section_step(label: str, content: str, source: str, score: int, title: str = "", level: str = "basic",
                          exclusions: list | None = None, pinned_version: str | None = None,
                          evidence_grounded: bool = False, previously_written: str = "",
                          existing_visuals: list | None = None) -> str:
    # The improve pass gets the SAME version as the draft. Without it a rewrite could
    # reintroduce another version's behaviour after the draft had it right. It also gets the
    # same `previously_written` context as the draft pass — otherwise the review/improve loop
    # can reintroduce the exact cross-section repetition it was asked to fix (2026-08-14).
    return llm_service.improve_section(
        section_label=label, content=content, source=source, score=score, title=title, level=level,
        exclusions=exclusions, pinned_version=pinned_version,
        evidence_grounded=evidence_grounded, previously_written=previously_written,
        # The improve pass needs them too, or it rewrites away the lead-in/lead-out the
        # draft pass just wrote for the visual.
        existing_visuals=existing_visuals,
    )


_MAX_EXERCISE_ATTEMPTS = 3  # per slot: retry an invalid item a couple of times before giving up


@DBOS.step(retries_allowed=False)
def _gen_exercises_step(
    kind: str, kind_label: str, title: str, topic: str, source: str, count: int, lesson_content: str = "",
    objective: str = "", avoid: list | None = None, pinned_version: str | None = None,
    evidence_grounded: bool = False, anchor_hints: list | None = None,
    rejection_context: dict | None = None, cognitive_angle: str = "",
) -> list:
    items = llm_service.generate_exercises(
        kind=kind, kind_label=kind_label, title=title, topic=topic, source=source, count=count,
        lesson_content=lesson_content, objective=objective, avoid=avoid,
        pinned_version=pinned_version, evidence_grounded=evidence_grounded,
        anchor_hints=anchor_hints, rejection_context=rejection_context,
        cognitive_angle=cognitive_angle,
    )
    if items is None:
        # Provider configured but call failed / output unparseable — fail the run
        # (leaves the lesson re-runnable) instead of persisting placeholder junk.
        raise LLMUnavailableError(f"LLM unavailable generating {kind_label} exercises")
    return items


def _defect_category(cand: dict, reference_defect: str | None) -> str:
    """Name what was wrong with a rejected item, in words the next prompt can act on."""
    if reference_defect:
        return "ungrounded_reference"
    if references_uncontained_code(cand):
        return "missing_code (the question mentions code but shows none; include the full snippet in the question)"
    return "invalid_or_duplicate"


def _gen_one_valid_slot(slot: dict, *, title: str, topic: str, source: str, lesson_content: str,
                        asked: list, accepted: list | None = None,
                        pinned_version: str | None = None,
                        evidence_grounded: bool = False,
                        evidence: str = "",
                        anchor_rejects: list | None = None,
                        rejection_context: dict | None = None,
                        rejection_log: list | None = None) -> dict | None:
    """Generate ONE valid item for a slot, retrying invalid output.

    A slot occasionally yields an item whose answer is not among its options (an
    unanswerable MCQ). Without a retry those slots are silently dropped and a lesson
    lands with 8/10 exercises. Each failed attempt's question is appended to `asked`,
    which both steers the retry to something different AND changes the prompt so the
    Redis response cache does not simply hand back the same invalid item. Returns the
    valid item, or None if every attempt failed (the slot is then genuinely left empty).

    Two gates, both deterministic and free:
      * `is_valid_exercise_item` — answerable at all (blank answer / answer not an option).
      * `is_clean_exercise_item` — no duplicate or equivalent options, no unparseable
        code options, and not a reworded duplicate of an item already kept (backlog B6).
    Exact-string dedup alone was not enough: the model reliably rephrases the same
    question across slots that share an objective, which reads as a distinct string."""
    kind = slot["kind"]
    cognitive_angle = slot.get("cognitive_angle", "")
    accepted = accepted if accepted is not None else []
    anchor_rejects = anchor_rejects if anchor_rejects is not None else []
    # The anchoring gate (Phase 2 D4) is a PREFERENCE ACROSS RETRIES, never a veto that can
    # cost an exercise. Measured on a real run: the model produced three successive recall
    # questions, the gate correctly rejected all three, and the slot yielded nothing — which
    # would ship a lesson with fewer than its ten exercises. An empty slot is strictly worse
    # for a learner than a mediocre-but-valid question, so the best base-valid candidate is
    # held here and returned if no attempt manages to anchor.
    fallback = None
    # Reasons from earlier rounds plus this one, so every retry is told what was wrong.
    # Copied: the caller owns `rejection_context` and merges `rejection_log` itself.
    feedback = {
        "defect_categories": list((rejection_context or {}).get("defect_categories") or []),
        "forbidden_references": list((rejection_context or {}).get("forbidden_references") or []),
    }
    free_vocab = "%s %s" % (title, topic)
    # Phase A anchoring-relevance fix (2026-08-18): for angles whose evidence is
    # intrinsically the lesson's OWN worked example (predict_output/trace_execution/
    # spot_the_bug — see CODE_GROUNDED_ANGLES), the lesson's fenced code blocks are a
    # SECOND, additive anchor pool alongside research evidence. "" for every other
    # angle — this is what keeps a conceptual MCQ's anchoring exactly as strict as
    # before; only code-grounded angles gain the extra pool.
    lesson_code_evidence = (
        extract_lesson_code_blocks(lesson_content) if cognitive_angle in CODE_GROUNDED_ANGLES else ""
    )
    # The gate's own extraction, handed to the prompt so the model is asked to anchor on a
    # named candidate rather than guess what would satisfy the check.
    hints = (evidence_anchor_candidates(evidence, topic=free_vocab, lesson_code_evidence=lesson_code_evidence)
             if (evidence or lesson_code_evidence) else [])
    for attempt in range(_MAX_EXERCISE_ATTEMPTS):
        items = _gen_exercises_step(
            slot["kind"], slot["kind_label"], title, topic, source, 1,
            lesson_content, objective=slot.get("objective", ""), avoid=asked,
            pinned_version=pinned_version, evidence_grounded=evidence_grounded,
            anchor_hints=hints,
            rejection_context=feedback if any(feedback.values()) else None,
            cognitive_angle=cognitive_angle,
        )
        cand = items[0] if items else None
        q = str((cand or {}).get("question", "")).strip()
        if cand:
            # Carry the slot's objective so duplicate detection can use the
            # same-answer-same-objective signal, which catches rewordings that
            # text similarity alone misses.
            cand.setdefault("objective", slot.get("objective", ""))
        # Phase 2 D4: a THIRD gate, and only when there is something to anchor against —
        # research evidence, OR (Phase A, 2026-08-18) the lesson's own code for
        # CODE_GROUNDED_ANGLES via `lesson_code_evidence`. Both "" for a seed-grounded
        # slot on a non-code-grounded angle, and the anchoring check returns no findings
        # when both are empty — so this cannot reject an item on a path with nothing to
        # anchor to either way.
        # Title+topic are discounted by the gate: a question that only names the lesson's own
        # marquee classes is answerable from the title, not the evidence.
        anchored = (is_anchored_exercise_item(cand, evidence, topic=free_vocab,
                                              lesson_code_evidence=lesson_code_evidence)
                    if cand else False)
        # find_reference_defect: catches a hallucinated URL/domain/filename (`docs.python`,
        # `www.python`, `index.html`) in the question or answer that this lesson never
        # actually mentioned — a seed-grounded slot has no `_evidence_block()` telling the
        # model not to invent a citation, and it did anyway (2026-08-14 pilot finding).
        # `lesson_content` is the SAME text the slot was generated from, so a real reference
        # the lesson taught (e.g. `python.org` as the download site) is never rejected.
        reference_defect = find_reference_defect(cand, lesson_content) if cand else None
        base_ok = (
            bool(cand) and is_valid_exercise_item(kind, cand)
            and is_clean_exercise_item(kind, cand, against=accepted)
            and reference_defect is None
        )
        if base_ok and anchored:
            return cand
        if base_ok and fallback is None:
            fallback = cand      # valid, just not anchored — kept so the slot cannot starve
        if cand:
            notes = [f["note"][:120] for f in validate_exercise_item(kind, cand)]
            notes += [f["note"][:120] for f in
                      validate_question_anchoring(cand, evidence, topic=free_vocab,
                                                  lesson_code_evidence=lesson_code_evidence)]
            if reference_defect:
                notes.append(f"ungrounded reference {reference_defect!r} not in lesson content")
            if not base_ok:
                category = _defect_category(cand, reference_defect)
                if category not in feedback["defect_categories"]:
                    feedback["defect_categories"].append(category)
                if reference_defect and reference_defect not in feedback["forbidden_references"]:
                    feedback["forbidden_references"].append(reference_defect)
            if rejection_log is not None and not base_ok:
                # Structured, not the raw rejected text — the replacement prompt is meant to
                # steer the model away from the DEFECT CLASS, not hand it its own rejected
                # question to lightly reword (2026-08-16, after Round 5 measured the model
                # reproducing the same hallucinated-reference habit every unguided retry).
                rejection_log.append({
                    "defect_category": category,
                    "reference": reference_defect,
                })
            if not anchored:
                anchor_rejects.append(slot.get("slot_key"))
            logger.info(
                "Slot %s attempt %s rejected: %s", slot.get("slot_key"), attempt + 1,
                "; ".join(notes) or "duplicate question",
            )
        if q:
            asked.append(q)  # cache-bust + anti-repeat so the next attempt differs
    if fallback is not None:
        logger.info(
            "Slot %s: no attempt anchored to the evidence after %s tries — keeping the best "
            "base-valid item rather than leaving the slot empty", slot.get("slot_key"),
            _MAX_EXERCISE_ATTEMPTS,
        )
    return fallback


@DBOS.step(retries_allowed=False)
def _audit_exercises_step(title: str, topic: str, lesson_content: str, exercises: list) -> list:
    """One structured audit call over a lesson's exercises. Checkpointed so a
    resumed workflow reuses the verdicts instead of paying for them twice.

    Never raises: unlike section generation, a failed audit must NOT fail the
    lesson. The exercises are already valid and answerable at this point — the
    audit only upgrades quality, so its absence degrades to pre-B7 behaviour."""
    try:
        verdicts = llm_service.review_exercises(
            title=title, topic=topic, lesson_content=lesson_content, exercises=exercises,
        )
    except Exception:
        logger.exception("Exercise audit failed for '%s' (non-fatal, keeping exercises)", title)
        return []
    return verdicts or []


_MAX_REPLACEMENT_ROUNDS = 2


def _fill_missing_exercise_slots_or_fail(
    slot_results: list, *, slot_sources: list, slot_evidences: list, title: str, topic: str,
    lesson_content: str, asked: list, accepted: list, pinned_version: str | None,
    content_id: str = "", total_slots: int | None = None, enforce: bool = True,
) -> list:
    """Cardinality contract (owner ruling, 2026-08-15, budget raised 2026-08-16 after Round 5
    measured it as the real bottleneck): "10 exercises" is the lesson's product/UI contract,
    not a soft target — a lesson that only produced 6-8 valid exercises after the
    deterministic gates rejected the rest must not silently ship as `generated`.

    TWO bounded replacement ROUNDS, each retrying only slots still empty (not unlimited —
    Round 5 showed the model reproducing the SAME hallucinated-reference habit on every
    unguided retry; more rounds without structured feedback would just burn quota on repeats
    of a defect already identified). Each replacement attempt is told, via
    `_replacement_rejection_block`, exactly what kind of defect and which specific tokens
    were already rejected for THAT slot — accumulated across both rounds — so it is steered
    away from the defect class rather than handed a blank slate to reproduce it differently.
    If the lesson still falls short of its planned slot count after both rounds, raises
    `ExerciseCardinalityError` — the run fails outright and stays re-runnable, exactly like
    an LLM outage, rather than quietly persisting fewer exercises than the contract promises.

    `enforce=False` (pass `llm_service.available` at the call site) skips the RAISE only,
    never the replacement rounds: dev-fallback mode (no provider configured) generates the
    SAME deterministic placeholder text for every slot by design, so it can never fill 10
    distinct slots and was never a real generation subject to this product contract in the
    first place. A real provider that comes up short must still fail outright."""
    total_slots = total_slots if total_slots is not None else len(slot_results)
    # slot_index -> accumulated structured rejection context, fed to the NEXT round's prompt.
    rejection_context_by_slot: dict = {}

    for round_num in range(1, _MAX_REPLACEMENT_ROUNDS + 1):
        missing = [i for i, (_slot, items) in enumerate(slot_results) if not items]
        if not missing:
            break
        logger.info(
            "Lesson %s: %s of %s exercise slot(s) empty before replacement round %s/%s",
            content_id or "?", len(missing), total_slots, round_num, _MAX_REPLACEMENT_ROUNDS,
        )
        for i in missing:
            slot = slot_results[i][0]
            rejection_log: list = []
            replacement = _gen_one_valid_slot(
                slot, title=title, topic=topic, source=slot_sources[i],
                lesson_content=lesson_content, asked=asked, accepted=accepted,
                pinned_version=pinned_version,
                evidence_grounded=slot_evidences[i],
                evidence=(slot_sources[i] if slot_evidences[i] else ""),
                rejection_context=rejection_context_by_slot.get(i),
                rejection_log=rejection_log,
            )
            if rejection_log:
                ctx = rejection_context_by_slot.setdefault(
                    i, {"defect_categories": [], "forbidden_references": []},
                )
                for entry in rejection_log:
                    cat = entry.get("defect_category")
                    if cat and cat not in ctx["defect_categories"]:
                        ctx["defect_categories"].append(cat)
                    ref = entry.get("reference")
                    if ref and ref not in ctx["forbidden_references"]:
                        ctx["forbidden_references"].append(ref)
            if replacement:
                slot_results[i] = (slot, [replacement])
                accepted.append(replacement)
                q = str(replacement.get("question", "")).strip()
                if q:
                    asked.append(q)

    still_missing = [s.get("slot_key") for s, items in slot_results if not items]
    if still_missing and enforce:
        raise ExerciseCardinalityError(
            f"Only {total_slots - len(still_missing)}/{total_slots} valid exercises could "
            f"be generated within the retry budget — missing slots: {', '.join(still_missing)}. "
            "Lesson left re-runnable."
        )
    return slot_results


def _review_exercises_step(slot_results: list, *, title: str, topic: str, source: str,
                           lesson_content: str, asked: list, accepted: list) -> list:
    """Backlog B7. Audit every generated exercise for answer correctness.

    ADVISORY BY DEFAULT (backlog B10). The audit flags, explains and prioritizes —
    it does NOT mutate content unless `EXERCISE_AUDIT_AUTOREGENERATE` is on. A
    deterministic validator is right by construction; an LLM reviewer is right
    only on average, and this one has been observed asserting confident falsehoods
    about content that was correct. Acting on those verdicts would replace GOOD
    exercises, so the authority to change content stays with the deterministic
    gate and human review.

    When mutation IS enabled, a flagged slot is regenerated ONCE. If the
    replacement is itself unusable the ORIGINAL is kept, never dropped: an
    audited-but-imperfect exercise beats an empty slot, and `_upsert_slot_exercise`
    would otherwise leave the previous generation's row in place anyway."""
    filled = [(i, slot, items[0]) for i, (slot, items) in enumerate(slot_results) if items]
    if not filled:
        return slot_results

    verdicts = _audit_exercises_step(
        title, topic, lesson_content, [item for _i, _slot, item in filled],
    )
    if not verdicts:
        return slot_results

    flagged = {v["index"]: v for v in verdicts}
    logger.info(
        "Exercise audit for '%s': %s of %s flagged (%s)", title, len(flagged), len(filled),
        ", ".join(f"#{i}:{v['verdict']}" for i, v in sorted(flagged.items())),
    )

    if not settings.EXERCISE_AUDIT_AUTOREGENERATE:
        for position, verdict in sorted(flagged.items()):
            _slot_index, slot, _item = filled[position]
            logger.warning(
                "ADVISORY (no change made) — slot %s flagged %s: %s",
                slot.get("slot_key"), verdict["verdict"], verdict["note"][:200],
            )
        return slot_results

    results = list(slot_results)
    for position, (slot_index, slot, original) in enumerate(filled):
        verdict = flagged.get(position)
        if not verdict:
            continue
        # Steer the retry away from the rejected question, and drop the original
        # from the dedup corpus so its replacement isn't rejected for resembling
        # the very item it is replacing.
        question = str(original.get("question", "")).strip()
        if question and question not in asked:
            asked.append(question)
        peers = [a for a in accepted if a is not original]
        replacement = _gen_one_valid_slot(
            slot, title=title, topic=topic, source=source,
            lesson_content=lesson_content, asked=asked, accepted=peers,
        )
        if replacement:
            results[slot_index] = (slot, [replacement])
            accepted[:] = peers + [replacement]
            logger.info("Slot %s regenerated after audit (%s): %s",
                        slot.get("slot_key"), verdict["verdict"], verdict["note"][:120])
        else:
            logger.warning("Slot %s flagged %s but regeneration failed — keeping the original: %s",
                           slot.get("slot_key"), verdict["verdict"], verdict["note"][:120])
    return results


@DBOS.step()
def _persist_sections_step(content_id: str, sections: list) -> None:
    """Idempotent: replace any existing sections for this lesson.

    The replace is DESTRUCTIVE, so it snapshots first. Before this, one accidental
    Regenerate could erase hand-authored teaching with no way back (it happened in
    production on 2026-08-06). The snapshot is what makes that click undoable —
    never remove it, and never add another path that deletes sections without one.

    Also preserves hand-authored `visual:` teaching blocks (2026-08-25 regression fix): a
    section's markdown is the ONLY place they live (no separate schema field), the generator
    never emits that syntax, and a plain overwrite silently deletes them. Read live before the
    delete/draft below, and splice each section_type's existing blocks onto the newly generated
    content of that SAME section_type — deterministically, never by asking the LLM to reproduce
    them. See `services/visual_preservation.py`.
    """
    db = SessionLocal()
    try:
        lid = UUID(content_id)

        existing_by_type = {
            row.section_type.value: row.content
            for row in db.query(LessonSection).filter(LessonSection.lesson_id == lid).all()
        }
        for s in sections:
            s["content"] = preserve_visuals(s["content"], existing_by_type.get(s["section_type"]))

        # DRAFT-FIRST (owner rule, 2026-08-06): "AI can never overwrite published work.
        # AI only proposes changes. Authors publish them." A published lesson has an
        # audience, so generated sections land in a draft the author reviews; the live
        # lesson is untouched. An unpublished lesson has no audience — writing straight
        # through keeps authoring fast where nothing is at stake.
        if lesson_is_published(db, lid):
            save_draft(db, lid, sections=sections, note="generated by AI — not published")
            return

        snapshot_lesson(db, lid, reason=REASON_REGENERATE)
        db.query(LessonSection).filter(LessonSection.lesson_id == lid).delete()
        for s in sections:
            db.add(LessonSection(
                lesson_id=lid,
                section_type=SectionType(s["section_type"]),
                content=s["content"],
                score=s["score"],
                rounds=s["rounds"],
                order_index=s["order_index"],
            ))
        db.commit()
    finally:
        db.close()


@DBOS.step()
def _gen_and_persist_glossary_step(content_id: str, title: str, lesson_content: str) -> None:
    """Best-effort: extract a small term/definition glossary from the lesson's own
    generated content. Never raises — a glossary miss shouldn't fail the lesson."""
    try:
        glossary = llm_service.generate_glossary(title=title, lesson_content=lesson_content)
    except Exception:
        logger.exception("Glossary generation failed for %s (non-fatal)", content_id)
        return
    if not glossary:
        return
    db = SessionLocal()
    try:
        db.query(ContentItem).filter(ContentItem.id == UUID(content_id)).update(
            {ContentItem.glossary: json.dumps(glossary)}
        )
        db.commit()
    finally:
        db.close()


@DBOS.step()
def _plan_exercises_step(title: str, lesson_content: str) -> list:
    """Metadata extraction + validation + slot planning, checkpointed.

    This MUST be a step, not workflow-body code: the metadata comes from an LLM
    call, so re-running it on crash-recovery replay can legitimately produce a
    different plan — and once slot keys are identity, a re-planned resume would
    remap learner attempt history onto the wrong slots. Checkpointing pins the
    plan to the run. Returns JSON-serializable slot dicts (DBOS persists the
    return value; pydantic objects would not round-trip)."""
    raw_metadata = llm_service.extract_lesson_metadata(title, lesson_content)
    validated_metadata = exercise_planner.validate_metadata(raw_metadata)
    slots = exercise_planner.plan_exercises(validated_metadata, target_count=10)
    logger.info(
        "Exercise Plan resolved for '%s': type=%s capabilities=%s slots=%s",
        title, validated_metadata.lesson_type, validated_metadata.exercise_capabilities, len(slots),
    )
    return [
        {"slot_key": s.slot_key, "kind": s.exercise_type.value, "kind_label": s.kind_label,
         "objective": s.objective, "cognitive_angle": s.cognitive_angle}
        for s in slots
    ]


def _is_placeholder_item(title: str, item: dict) -> bool:
    """Dev/quota-fallback junk. Under delete+reinsert this merely persisted a bad
    row; under upsert it would OVERWRITE a good exercise with junk — so the filter
    that used to guard only fill-gaps now guards every persistence path."""
    q, sol = str(item.get("question") or ""), str(item.get("solution") or "")
    return sol.startswith("Configure HF_TOKEN") or q.startswith(f"[{title}]")


def _upsert_slot_exercise(db, lid: UUID, slot: dict, item: dict, title: str, order_allocator) -> str:
    """Upsert ONE planned slot. Returns 'inserted' | 'updated' | 'skipped'.

    A slot with no valid item leaves any existing exercise untouched — a failed
    generation must never remove content a learner may have attempted. Updates
    keep the row's primary key (attempt history stays attached) and its
    order_index (admin reordering is content curation, not identity).

    `order_allocator` is consumed ONLY on insert, and only after the item has
    passed validation — so a skipped or updated slot never burns a position and
    the inserted rows stay contiguous."""
    kind = slot["kind"]
    if not item or not is_valid_exercise_item(kind, item) or _is_placeholder_item(title, item):
        return "skipped"
    options = item.get("options")
    options_str = json.dumps(options) if isinstance(options, list) and options else None
    fields = {
        "question": str(item.get("question", "")).strip() or "Untitled question",
        "options": options_str,
        "answer": (str(item["answer"]) if item.get("answer") is not None else None),
        "solution": (str(item["solution"]) if item.get("solution") is not None else None),
        "objective": slot.get("objective") or None,
    }
    existing = (
        db.query(Exercise)
        .filter(Exercise.lesson_id == lid, Exercise.slot_key == slot["slot_key"])
        .first()
    )
    if existing:
        for key, value in fields.items():
            setattr(existing, key, value)
        db.add(existing)
        # Flush so the revision is computed from the UPDATED content, not the
        # stale in-session values. Byte-identical content finds its existing
        # revision and creates nothing (task 3.7).
        db.flush()
        get_or_create_revision(db, existing)
        return "updated"
    row = Exercise(
        lesson_id=lid,
        exercise_type=ExerciseType(kind),
        slot_key=slot["slot_key"],
        order_index=order_allocator.next(),
        **fields,
    )
    db.add(row)
    db.flush()  # assigns row.id, which the revision references
    get_or_create_revision(db, row)
    return "inserted"


def _open_draft_sections(db, lesson_id):
    """Sections already parked on this lesson's open draft by the sections step —
    so persisting exercises extends that same proposal instead of replacing it."""
    from app.domains.curriculum.services.lesson_revisions import get_open_draft
    draft = get_open_draft(db, lesson_id)
    return draft.sections if draft else None


def _draft_citations(db, lesson_id, run_id: str, citations: list) -> list:
    """Merge proposed citations into the open draft's payload, de-duplicated by chunk.

    The draft-side twin of the live append: `_ground_source_step` proposes the lesson-level
    retrieval and `_append_citations_step` adds each consumer's own evidence, so the payload has to
    accumulate across steps rather than be overwritten. De-duplication is by `chunk_id` for the same
    reason it is live — several sections legitimately retrieve the same chunk, and a learner should
    see one entry per source.
    """
    from app.domains.curriculum.services.lesson_revisions import get_open_draft
    draft = get_open_draft(db, lesson_id)
    merged = list(draft.citations or []) if draft and draft.citations is not None else []
    seen = {c.get("chunk_id") for c in merged if c.get("chunk_id")}
    for cit in citations:
        cid = cit.get("chunk_id")
        if cid and cid in seen:
            continue
        if cid:
            seen.add(cid)
        merged.append({
            "chunk_id": cid,
            "data_source_id": cit.get("data_source_id"),
            "run_id": run_id,
            "source_name": cit.get("source_name"),
            "snippet": cit.get("snippet") or "",
            "score": cit.get("score"),
            "composite_rank": cit.get("composite_rank"),
            "method": cit.get("method", "fallback"),
            "order_index": len(merged),
        })
    return merged

@DBOS.step()
def _persist_exercises_step(content_id: str, title: str, slot_results: list) -> int:
    """Upsert every planned slot by (lesson_id, slot_key). NEVER deletes:
    exercise rows are referenced by learner attempts, and the old delete+
    reinsert here is exactly what destroyed attempt history (Stage 1's bug).
    Admin-authored exercises (slot_key NULL) are invisible to this step.
    Returns the number of planned slots holding a live exercise afterwards."""
    db = SessionLocal()
    try:
        lid = UUID(content_id)

        # Same draft-first rule as sections: proposed exercises join the open draft
        # instead of replacing what learners are answering right now. (Live upserts
        # below still never delete — attempts reference these rows, Stage 1's bug.)
        if lesson_is_published(db, lid):
            proposed = []
            for slot, items in slot_results:
                item = items[0] if items else None
                if not item:
                    continue
                proposed.append({
                    "slot_key": slot.get("slot_key"),
                    "exercise_type": slot.get("type") or "mcq",
                    "question": item.get("question"),
                    "options": json.dumps(item.get("options")) if isinstance(item.get("options"), list) else item.get("options"),
                    "answer": item.get("answer"),
                    "solution": item.get("solution"),
                    "objective": item.get("objective"),
                    "order_index": len(proposed),
                })
            draft = save_draft(db, lid, sections=(_open_draft_sections(db, lid) or []),
                               exercises=proposed, note="generated by AI — not published")
            return len(proposed)

        allocator = allocate_presentation_order(db, lid)
        for slot, items in slot_results:
            item = items[0] if items else None
            _upsert_slot_exercise(db, lid, slot, item, title, order_allocator=allocator)
        db.commit()
        live = (
            db.query(Exercise)
            .filter(Exercise.lesson_id == lid, Exercise.slot_key.isnot(None))
            .count()
        )
        return live
    finally:
        db.close()


@DBOS.step()
def _finish_run_step(content_id: str, run_id: str, section_count: int, exercise_count: int) -> None:
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        lesson = db.query(ContentItem).filter(ContentItem.id == UUID(content_id)).first()
        if lesson:
            lesson.generation_status = GenerationStatus.generated
            lesson.version = (lesson.version or 1) + 1
            db.add(lesson)
        db.query(GenerationRun).filter(GenerationRun.id == UUID(run_id)).update(
            {GenerationRun.status: GenerationRunStatus.generated, GenerationRun.finished_at: now}
        )
        db.commit()
        logger.info("Lesson %s generated: %s sections, %s exercises", content_id, section_count, exercise_count)
    finally:
        db.close()


@DBOS.step()
def _fail_run_step(content_id: str, run_id: str, error: str, *, was_cancelled: bool = False) -> None:
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        db.query(ContentItem).filter(ContentItem.id == UUID(content_id)).update(
            {ContentItem.generation_status: GenerationStatus.failed, ContentItem.generation_error: error[:1000]}
        )
        values = {
            GenerationRun.status: GenerationRunStatus.failed,
            GenerationRun.finished_at: now,
            GenerationRun.error: error[:1000],
        }
        if was_cancelled:
            # `status` stays `failed` (same re-runnable path as any other failure) — this
            # flag is the ONLY thing that lets the UI say "Generation cancelled" instead
            # of "Generation failed" (design D3).
            values[GenerationRun.was_cancelled] = True
        db.query(GenerationRun).filter(GenerationRun.id == UUID(run_id)).update(values)
        db.commit()
    finally:
        db.close()


class GenerationCancelledError(Exception):
    """Raised by `_check_cancelled` when an admin has requested cancellation. Caught by
    each workflow's existing top-level `except Exception` — reuses the SAME failure path
    every other exception already takes (`_fail_run_step`, `_notify_failure_step`), just
    passing `was_cancelled=True` through so the UI can tell the two apart.

    Deliberately a plain exception, not raised from inside a `@DBOS.step()` — the check
    itself must read live DB state on every call (including on a resumed/replayed
    workflow), and a step's checkpointing would instead freeze whatever it saw the first
    time, silently ignoring a cancellation requested after that."""


def _check_cancelled(run_id: str) -> None:
    """Cooperative cancellation check, called BETWEEN existing step boundaries (never
    inside a step, never a step itself — see `GenerationCancelledError`'s docstring for
    why). Raises if an admin has requested cancellation since the run started.

    NOT wired to `DBOS.cancel_workflow()`: that only preempts ASYNC `preemptible=True`
    steps (verified against the vendored `dbos==2.23.0` source — `_core.py`'s
    `_run_preemptible_step`), and every step in this module is a plain synchronous
    `@DBOS.step()`. This plain DB read is what actually makes cancellation possible here,
    at the cost of only taking effect between steps rather than instantly."""
    db = SessionLocal()
    try:
        row = (
            db.query(GenerationRun.cancel_requested)
            .filter(GenerationRun.id == UUID(run_id))
            .first()
        )
        if row and row[0]:
            raise GenerationCancelledError("Generation was cancelled by an admin")
    finally:
        db.close()


@DBOS.step()
def _set_review_status_step(run_id: str, review_status: str) -> None:
    db = SessionLocal()
    try:
        db.query(GenerationRun).filter(GenerationRun.id == UUID(run_id)).update(
            {GenerationRun.review_status: review_status}
        )
        db.commit()
    finally:
        db.close()


@DBOS.step()
def _review_lesson_step(content_id: str, run_id: str) -> None:
    """Independent lesson-quality review (validators + one AI review call),
    persisted as a LessonReviewRun. Same failure posture as _notify_failure_step:
    catches and logs EVERYTHING internally — a review hiccup (a nice-to-have)
    must never fail the admin's generation workflow. Sets
    GenerationRun.review_status to completed/failed accordingly."""
    db = SessionLocal()
    try:
        lesson = db.query(ContentItem).filter(ContentItem.id == UUID(content_id)).first()
        if not lesson:
            logger.warning("Review skipped: lesson %s no longer exists", content_id)
            return
        result = compute_review(lesson)
        review_repository.save(
            db, lesson_id=lesson.id, generation_run_id=UUID(run_id), result=result,
        )
        db.query(GenerationRun).filter(GenerationRun.id == UUID(run_id)).update(
            {GenerationRun.review_status: "completed"}
        )
        db.commit()
        logger.info(
            "Lesson %s reviewed: overall=%s findings=%s",
            content_id, result["overall_score"], result["finding_count"],
        )
        _send_review_scores(run_id, result)
    except Exception as exc:  # noqa: BLE001 - review must never fail generation
        logger.exception("Lesson review failed for %s (non-fatal): %s", content_id, exc)
        try:
            db.rollback()
            db.query(GenerationRun).filter(GenerationRun.id == UUID(run_id)).update(
                {GenerationRun.review_status: "failed"}
            )
            db.commit()
        except Exception:
            logger.exception("Could not record review failure for run %s", run_id)
    finally:
        db.close()


@DBOS.step()
def _notify_failure_step(content_id: str, error: str) -> None:
    """Best-effort admin alert for a failed generation run — a separate,
    discrete step (rather than folded into `_fail_run_step`) so an email-send
    hiccup can't affect the DB-write step's checkpoint semantics."""
    db = SessionLocal()
    try:
        lesson = db.query(ContentItem).filter(ContentItem.id == UUID(content_id)).first()
        admins = db.query(User).filter(User.role == UserRole.admin, User.is_active.is_(True)).all()
        send_generation_failed_admin_email(
            [a.email for a in admins],
            content_id=content_id,
            lesson_title=lesson.title if lesson else "Unknown lesson",
            error=error,
        )
    except Exception:
        logger.exception("Failed to send generation-failure admin email for %s", content_id)
    finally:
        db.close()


def _run_seed(content_id: str, run_id: str, *_a, **_k) -> str:
    """The trace id seed for a run's workflow: its run id, so the admin dashboard can
    link a GenerationRun row straight to its Langfuse trace."""
    return str(run_id)


# The automatic review's scores (0-10), sent to the run's Langfuse trace so quality sits
# next to cost and can be filtered and charted there.
REVIEW_SCORE_FIELDS = {
    "lesson_review_overall": "overall_score",
    "lesson_review_accuracy": "accuracy_score",
    "lesson_review_pedagogy": "pedagogy_score",
    "lesson_review_completeness": "completeness_score",
    "lesson_review_beginner": "beginner_score",
}


def _send_review_scores(run_id: str, result: dict) -> None:
    comment = f"{result.get('finding_count', 0)} finding(s), {result.get('error_count', 0)} error(s)"
    for name, field in REVIEW_SCORE_FIELDS.items():
        if result.get(field) is not None:
            tracing.score_trace(run_id, name, result[field],
                                comment=comment if name == "lesson_review_overall" else None)


def _trace_outcome(_result, content_id: str, run_id: str, *_a, **_k) -> dict:
    """What a generate, fill-gaps or revise run produced, as the Langfuse trace output: a few counts
    and scores read back from the database, never lesson text. Only called while
    tracing is on (see tracing.traced)."""
    from app.domains.curriculum.models.content import LessonReviewRun

    db = SessionLocal()
    try:
        lesson = db.query(ContentItem).filter(ContentItem.id == UUID(content_id)).first()
        if not lesson:
            return {"status": "lesson deleted"}
        run = db.query(GenerationRun).filter(GenerationRun.id == UUID(run_id)).first()
        scores = [s for (s,) in db.query(LessonSection.score)
                  .filter(LessonSection.lesson_id == lesson.id)
                  .order_by(LessonSection.order_index)]
        review = (db.query(LessonReviewRun)
                  .filter(LessonReviewRun.generation_run_id == UUID(run_id)).first())
        status = lesson.generation_status
        return {
            "status": getattr(status, "value", status),
            "error": lesson.generation_error,
            "run_status": getattr(run.status, "value", run.status) if run else None,
            "sections": len(scores),
            "section_scores": scores,
            "exercises": db.query(Exercise).filter(Exercise.lesson_id == lesson.id).count(),
            "citations": db.query(LessonCitation).filter(LessonCitation.lesson_id == lesson.id).count(),
            "review_score": review.overall_score if review else None,
            "review_findings": review.finding_count if review else None,
        }
    finally:
        db.close()


# ============================== Workflow ==============================
@DBOS.workflow()
@tracing.traced("generate-lesson", content=tracing.AUTHORING,
                input=lambda content_id, run_id, *a, **k: {"content_id": content_id, "run_id": run_id},
                output=_trace_outcome, trace_seed=_run_seed)
def generate_lesson_workflow(content_id: str, run_id: str, run_review: bool = True,
                             sections_only: bool = False) -> None:
    """Durable end-to-end generation. Each step is checkpointed; on restart the
    workflow resumes from the last completed step. `run_review=True` (single-
    lesson default) runs the independent quality review after generation;
    bulk generate-all passes False to keep it cheap.

    `sections_only=True` stops after the four sections: no glossary, no exercise
    planning/generation. Used by the Sections milestone, where sections are reviewed and
    frozen BEFORE any exercise is generated from them — so generating exercises now would
    be work thrown away the moment a section is revised. Exercises are added afterwards by
    the fill-gaps path, which sees the 0 exercises as a gap to fill."""
    try:
        _start_run_step(content_id, run_id)
        ctx = _ground_source_step(content_id, run_id)
        _check_cancelled(run_id)
        title, topic, source, level = ctx["title"], ctx["topic"], ctx["source"], ctx["level"]
        exclusions = ctx.get("exclusions") or []
        # `.get` with a default, not `ctx["research"]`: a run CHECKPOINTED BEFORE this
        # change resumes with the old dict shape, and a KeyError there would strand a
        # lesson mid-generation on deploy.
        research = ctx.get("research") or {"enabled": False}
        used_citations: list = []

        sections = []
        section_texts = []
        # Hand-authored visuals already in this lesson, so the prose can teach with them.
        visuals_by_type = _existing_visuals_step(content_id)
        for order, (section_type, label, instructions) in enumerate(SECTION_PLAN):
            previously_written = "\n\n".join(section_texts)[-1500:]
            # Per-consumer retrieval (task 5.3). `section_source` is the lesson's base
            # `source` unless research is enabled AND returns something — so with no pack
            # this loop passes the identical string it always has.
            section_source = source
            section_evidence = False
            if research.get("enabled"):
                got = _retrieve_evidence_step(
                    content_id, research["framework_id"],
                    f"{title} {topic} {label} {instructions}".strip(),
                    "", list(_SECTION_EVIDENCE_BIAS.get(label, ())),
                    research.get("pinned_version"),
                )
                if got["source"]:
                    section_source = got["source"]
                    section_evidence = True
                    used_citations.extend(got["citations"])
            section_visuals = visuals_by_type.get(section_type.value) or None
            content = _gen_section_step(label, instructions, title, topic, section_source, level,
                                       previously_written, exclusions,
                                       research.get("pinned_version"), section_evidence,
                                       section_visuals)
            score = _score_section_step(label, content, title, level)
            rounds = 0
            while score < SCORE_THRESHOLD and rounds < MAX_IMPROVE_ROUNDS:
                rounds += 1
                # The improve pass sees the SAME evidence the draft was written from.
                # Handing it the lesson-level source instead would ask the model to fix a
                # section against material it never read.
                content = _improve_section_step(label, content, section_source, score, title, level,
                                                exclusions, research.get("pinned_version"),
                                                section_evidence, previously_written,
                                                section_visuals)
                score = _score_section_step(label, content, title, level)
            sections.append({
                "section_type": section_type.value,
                "content": content,
                "score": score,
                "rounds": rounds,
                "order_index": order,
            })
            section_texts.append(f"### {label}\n{content}")
        _persist_sections_step(content_id, sections)
        _check_cancelled(run_id)

        if sections_only:
            # Stop at sections. Glossary and exercises are deliberately deferred to the
            # exercises milestone (fill-gaps sees 0 exercises as a gap). Mark the run
            # finished with 0 exercises so the lesson still lands in `generated`.
            # Citations = the UNION of every chunk that actually grounded this run,
            # not just the lesson-level retrieval. No-op when research is off.
            _append_citations_step(content_id, run_id, used_citations)
            _finish_run_step(content_id, run_id, len(sections), 0)
        else:
            # Ground exercises in what the lesson actually taught, not just the raw source.
            lesson_content = "\n\n".join(section_texts)[:MAX_SOURCE_CHARS]

            _gen_and_persist_glossary_step(content_id, title, lesson_content)

            # 5. Plan exercises inside a checkpointed step — a resumed workflow must
            # reuse its original plan, never re-derive one from a fresh LLM call.
            exercise_slots = _plan_exercises_step(title, lesson_content)

            slot_results = []
            # Per-slot source/evidence, kept parallel to slot_results so the bounded
            # replacement pass below can retry a missing slot with the SAME grounding
            # it was originally planned against, not the lesson-level fallback source.
            slot_sources: list = []
            slot_evidences: list = []
            # Task 4.6: an over-strict anchoring gate that rejects everything must look
            # DIFFERENT from a lesson that simply had little to ask about. Counted per run
            # and logged below.
            anchor_rejects: list = []
            asked: list[str] = []   # questions already generated (anti-repeat, prompt-side)
            accepted: list[dict] = []  # items actually kept (dedup gate, deterministic-side)
            for slot in exercise_slots:
                # Per-slot retrieval (task 5.4). Slots are planned round-robin over the
                # lesson's objectives, so each one asks for evidence about ITS objective
                # rather than sharing one lesson-wide source — which is what lets two
                # slots on different objectives be grounded in different material.
                slot_source = source
                slot_evidence = False
                if research.get("enabled"):
                    objective = slot.get("objective", "")
                    got = _retrieve_evidence_step(
                        content_id, research["framework_id"],
                        f"{title} {topic} {objective}".strip(),
                        objective, [], research.get("pinned_version"),
                    )
                    if got["source"]:
                        slot_source = got["source"]
                        slot_evidence = True
                        used_citations.extend(got["citations"])
                slot_sources.append(slot_source)
                slot_evidences.append(slot_evidence)
                item = _gen_one_valid_slot(
                    slot, title=title, topic=topic, source=slot_source,
                    lesson_content=lesson_content, asked=asked, accepted=accepted,
                    pinned_version=research.get("pinned_version"),
                    evidence_grounded=slot_evidence,
                    evidence=(slot_source if slot_evidence else ""),
                    anchor_rejects=anchor_rejects,
                )
                slot_results.append((slot, [item] if item else []))
                if item:
                    accepted.append(item)
                    q = str(item.get("question", "")).strip()
                    if q:
                        asked.append(q)

            if anchor_rejects:
                logger.info(
                    "Evidence-anchoring gate rejected %s attempt(s) across %s slot(s) for "
                    "lesson %s: %s", len(anchor_rejects), len(set(anchor_rejects)),
                    content_id, sorted(set(anchor_rejects)),
                )

            slot_results = _fill_missing_exercise_slots_or_fail(
                slot_results, slot_sources=slot_sources, slot_evidences=slot_evidences,
                title=title, topic=topic, lesson_content=lesson_content,
                asked=asked, accepted=accepted, pinned_version=research.get("pinned_version"),
                content_id=content_id, total_slots=len(exercise_slots),
                enforce=llm_service.available,
            )

            # 6. Exercise answer review (backlog B7). Sections have had a scored
            # review loop since day one; exercises shipped ungated, so a wrong
            # answer reached learners silently. ONE call reviews all slots.
            slot_results = _review_exercises_step(
                slot_results, title=title, topic=topic, source=source,
                lesson_content=lesson_content, asked=asked, accepted=accepted,
            )
            exercise_count = _persist_exercises_step(content_id, title, slot_results)
            _check_cancelled(run_id)

            # Citations = the UNION of every chunk that actually grounded this run,
            # not just the lesson-level retrieval. No-op when research is off.
            _append_citations_step(content_id, run_id, used_citations)
            _finish_run_step(content_id, run_id, len(sections), exercise_count)

        # Independent quality review — after generation is fully finished, so a
        # review failure can never affect the lesson's own generated status.
        if run_review:
            _review_lesson_step(content_id, run_id)
        else:
            _set_review_status_step(run_id, "skipped")
    except Exception as exc:  # noqa: BLE001 - record failure, then surface to DBOS
        cancelled = isinstance(exc, GenerationCancelledError)
        if cancelled:
            logger.info("Lesson generation cancelled for %s", content_id)
        else:
            logger.exception("Lesson generation failed for %s: %s", content_id, exc)
        _fail_run_step(content_id, run_id, str(exc), was_cancelled=cancelled)
        _notify_failure_step(content_id, str(exc))
        raise


# ======================== Fill-gaps: steps + workflow ========================
@DBOS.step()
def _fill_gaps_plan_step(content_id: str) -> dict:
    """Diff the lesson against SECTION_PLAN/EXERCISE_PLAN to find what's missing."""
    db = SessionLocal()
    try:
        lesson = db.query(ContentItem).filter(ContentItem.id == UUID(content_id)).first()
        if not lesson:
            raise ValueError(f"Lesson {content_id} not found")

        by_type = {}
        for s in lesson.sections:
            by_type.setdefault(s.section_type, s)
        missing_sections = [
            {"order": order, "section_type": stype.value, "label": label, "instructions": instr}
            for order, (stype, label, instr) in enumerate(SECTION_PLAN)
            if not (by_type.get(stype) and (by_type[stype].content or "").strip())
        ]

        existing_section_texts = [
            f"### {label}\n{by_type[stype].content}"
            for (stype, label, _instr) in SECTION_PLAN
            if by_type.get(stype) and (by_type[stype].content or "").strip()
        ]
        lesson_content = "\n\n".join(existing_section_texts)[:MAX_SOURCE_CHARS]
        raw_metadata = llm_service.extract_lesson_metadata(lesson.title, lesson_content)
        validated_metadata = exercise_planner.validate_metadata(raw_metadata)
        expected_slots = exercise_planner.plan_exercises(validated_metadata, target_count=10)

        # Slot-based gap detection: a gap is a planned slot_key with no exercise
        # row, not a per-type count shortfall. Backfilled legacy keys
        # ("mcq.std.00"…) match the planner's keys, so pre-Stage-2 exercises
        # satisfy their slots naturally; admin-authored rows (slot_key NULL)
        # neither fill a slot nor count against one.
        filled_keys = {e.slot_key for e in lesson.exercises if e.slot_key}
        missing_slots = [
            {"slot_key": s.slot_key, "kind": s.exercise_type.value,
             "kind_label": s.kind_label, "objective": s.objective,
             "cognitive_angle": s.cognitive_angle}
            for s in expected_slots
            if s.slot_key not in filled_keys
        ]

        kept = [
            label for (stype, label, _instr) in SECTION_PLAN
            if by_type.get(stype) and (by_type[stype].content or "").strip()
        ]

        source = _build_source(db, lesson) if (missing_sections or missing_slots) else ""
        level = getattr(lesson.level, "value", lesson.level) or "basic"
        return {
            "title": lesson.title, "topic": lesson.topic or "", "source": source, "level": level,
            "exclusions": _parse_exclusions(lesson.raw_content or ""),
            "missing_sections": missing_sections, "missing_slots": missing_slots, "kept": kept,
            # Questions already on the lesson — seed the anti-repeat list so a partial
            # fill does not re-ask what earlier slots already cover.
            "existing_questions": [ (e.question or "").strip() for e in lesson.exercises if (e.question or "").strip() ],
            # The same exercises as full items, for the DETERMINISTIC dedup gate.
            # `existing_questions` only steers the prompt; without answers and
            # objectives `is_clean_exercise_item` cannot apply the same-answer
            # signal, and a filled gap could duplicate an exercise already present.
            "existing_items": [
                {"question": (e.question or "").strip(), "answer": (e.answer or "").strip(),
                 "objective": e.objective or ""}
                for e in lesson.exercises if (e.question or "").strip()
            ],
            "existing_section_texts": existing_section_texts,
            # No exercise COUNT here on purpose: it was used as a starting
            # order_index, which is only a free position when a lesson's
            # positions start at 0 and are contiguous. Presentation order now
            # comes from allocate_presentation_order() alone. Re-adding a count
            # here re-arms exactly that bug.
            "glossary_missing": not (lesson.glossary or "").strip(),
        }
    finally:
        db.close()


@DBOS.step()
def _persist_fill_section_step(
    content_id: str, section_type: str, content: str, score: int, rounds: int, order_index: int,
) -> None:
    """Idempotent upsert of ONE section — unlike _persist_sections_step, never
    touches the lesson's other (already-complete) sections."""
    db = SessionLocal()
    try:
        lid = UUID(content_id)
        snapshot_lesson(db, lid, reason=REASON_FILL_GAPS)
        stype = SectionType(section_type)
        existing = (
            db.query(LessonSection)
            .filter(LessonSection.lesson_id == lid, LessonSection.section_type == stype)
            .first()
        )
        if existing:
            existing.content, existing.score, existing.rounds = content, score, rounds
            db.add(existing)
        else:
            db.add(LessonSection(
                lesson_id=lid, section_type=stype, content=content,
                score=score, rounds=rounds, order_index=order_index,
            ))
        db.commit()
    finally:
        db.close()


@DBOS.step()
def _persist_fill_exercises_step(content_id: str, title: str, slot_results: list) -> int:
    """Upsert the missing slots this fill-gaps run generated for. Fill-gaps only
    targets empty slots, so these are normally inserts — but the same
    (lesson_id, slot_key) upsert as full generation keeps a DBOS step retry
    from double-inserting a slot. Returns the count of slots filled.

    The `start_order` parameter is gone: it was the caller's exercise COUNT,
    which is only a free position when the lesson's positions happen to start at
    0 and be contiguous. The allocator reads the real maximum instead."""
    db = SessionLocal()
    try:
        lid = UUID(content_id)
        allocator = allocate_presentation_order(db, lid)
        added = 0
        for slot, items in slot_results:
            item = items[0] if items else None
            outcome = _upsert_slot_exercise(db, lid, slot, item, title, order_allocator=allocator)
            if outcome != "skipped":
                added += 1
        db.commit()
        return added
    finally:
        db.close()


@DBOS.step()
def _finish_fill_gaps_step(content_id: str, run_id: str, sections_added: list, exercises_added: int, kept: list) -> None:
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        lesson = db.query(ContentItem).filter(ContentItem.id == UUID(content_id)).first()
        if lesson:
            lesson.generation_status = GenerationStatus.generated
            lesson.generation_error = None
            db.add(lesson)
        summary = (
            f"Filled {len(sections_added)} section(s) and added {exercises_added} exercise(s); "
            f"kept {len(kept)} existing section(s)."
            if (sections_added or exercises_added)
            else "Lesson already complete — nothing to regenerate (0 tokens used)."
        )
        db.query(GenerationRun).filter(GenerationRun.id == UUID(run_id)).update({
            GenerationRun.status: GenerationRunStatus.generated,
            GenerationRun.finished_at: now,
            GenerationRun.result_summary: summary,
        })
        db.commit()
        logger.info("Lesson %s fill-gaps: %s", content_id, summary)
    finally:
        db.close()


@DBOS.workflow()
@tracing.traced("fill-lesson-gaps", content=tracing.AUTHORING,
                input=lambda content_id, run_id, *a, **k: {"content_id": content_id, "run_id": run_id},
                output=_trace_outcome, trace_seed=_run_seed)
def fill_gaps_workflow(content_id: str, run_id: str, run_review: bool = True) -> None:
    """Durable, token-frugal regenerate: only the missing/empty sections and
    exercise kinds. Existing content is never touched. `run_review=True`
    reviews the now-complete lesson after the gaps are filled."""
    try:
        _start_run_step(content_id, run_id)
        plan = _fill_gaps_plan_step(content_id)
        _check_cancelled(run_id)
        title, topic, source, level = plan["title"], plan["topic"], plan["source"], plan["level"]
        exclusions = plan.get("exclusions") or []

        section_texts = list(plan["existing_section_texts"])
        sections_added = []
        for m in plan["missing_sections"]:
            label = m["label"]
            previously_written = "\n\n".join(section_texts)[-1500:]
            content = _gen_section_step(label, m["instructions"], title, topic, source, level, previously_written, exclusions)
            score = _score_section_step(label, content, title, level)
            rounds = 0
            while score < SCORE_THRESHOLD and rounds < MAX_IMPROVE_ROUNDS:
                rounds += 1
                content = _improve_section_step(label, content, source, score, title, level, exclusions,
                                                previously_written=previously_written)
                score = _score_section_step(label, content, title, level)
            _persist_fill_section_step(content_id, m["section_type"], content, score, rounds, m["order"])
            sections_added.append(label)
            section_texts.append(f"### {label}\n{content}")

        lesson_content = "\n\n".join(section_texts)[:MAX_SOURCE_CHARS]

        if plan["glossary_missing"]:
            _gen_and_persist_glossary_step(content_id, title, lesson_content)

        exercises_added = 0
        slot_results = []
        asked: list[str] = list(plan.get("existing_questions") or [])  # anti-repeat seed
        # Seed the deterministic dedup gate with what the lesson ALREADY has, so a
        # filled gap cannot re-ask a question the surviving exercises already cover.
        accepted: list[dict] = list(plan.get("existing_items") or [])
        for slot in plan["missing_slots"]:
            item = _gen_one_valid_slot(
                slot, title=title, topic=topic, source=source,
                lesson_content=lesson_content, asked=asked, accepted=accepted,
            )
            slot_results.append((slot, [item] if item else []))
            if item:
                accepted.append(item)
                q = str(item.get("question", "")).strip()
                if q:
                    asked.append(q)
        if slot_results:
            exercises_added = _persist_fill_exercises_step(content_id, title, slot_results)
        _check_cancelled(run_id)

        _finish_fill_gaps_step(content_id, run_id, sections_added, exercises_added, plan["kept"])

        if run_review:
            _review_lesson_step(content_id, run_id)
        else:
            _set_review_status_step(run_id, "skipped")
    except Exception as exc:  # noqa: BLE001 - record failure, then surface to DBOS
        cancelled = isinstance(exc, GenerationCancelledError)
        if cancelled:
            logger.info("Fill-gaps cancelled for %s", content_id)
        else:
            logger.exception("Fill-gaps failed for %s: %s", content_id, exc)
        _fail_run_step(content_id, run_id, str(exc), was_cancelled=cancelled)
        _notify_failure_step(content_id, str(exc))
        raise


# ========================== Revise: steps + workflow ==========================
@DBOS.step()
def _revise_plan_step(content_id: str) -> dict:
    db = SessionLocal()
    try:
        lesson = db.query(ContentItem).filter(ContentItem.id == UUID(content_id)).first()
        if not lesson:
            raise ValueError(f"Lesson {content_id} not found")
        sections = [s for s in lesson.sections if (s.content or "").strip()]
        if not sections:
            raise ValueError("This lesson has no generated sections to revise")
        source = _build_source(db, lesson)
        level = getattr(lesson.level, "value", lesson.level) or "basic"
        labels = {stype: lbl for stype, lbl, _instr in SECTION_PLAN}
        section_list = [
            {
                "id": str(s.id), "label": labels.get(s.section_type, s.section_type.value),
                "content": s.content,
            }
            for s in sections
        ]
        return {
            "title": lesson.title, "topic": lesson.topic or "", "source": source, "level": level,
            "sections": section_list,
        }
    finally:
        db.close()


@DBOS.step(retries_allowed=False)
def _revise_section_step(label: str, content: str, instruction: str, title: str, topic: str, source: str):
    """Returns revised text, or None if the provider is unavailable — the workflow
    treats that as a skip (partial-failure friendly), not an abort."""
    return llm_service.revise_section(
        section_label=label, content=content, instruction=instruction, title=title, topic=topic, source=source,
    )


@DBOS.step()
def _persist_revised_section_step(section_id: str, content: str, score: int) -> None:
    """Committed per-section so a mid-run provider outage doesn't lose earlier work."""
    db = SessionLocal()
    try:
        section = db.query(LessonSection).filter(LessonSection.id == UUID(section_id)).first()
        if section:
            snapshot_lesson(db, section.lesson_id, reason=REASON_REVISE)
            # Whole-lesson AI revise hits the same 2026-08-25 visual regression as the
            # generate path — the LLM rewrite has no `visual:` fences, so persisting it
            # raw deletes hand-authored teaching visuals. Splice them back first.
            content = preserve_visuals(content, section.content)
            section.content = content
            section.score = score
            db.add(section)
            db.commit()
    finally:
        db.close()


@DBOS.step()
def _finish_revise_step(content_id: str, run_id: str, revised: list, failed: list) -> None:
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        lesson = db.query(ContentItem).filter(ContentItem.id == UUID(content_id)).first()
        if lesson:
            lesson.generation_status = GenerationStatus.generated
            if revised:
                lesson.version = (lesson.version or 1) + 1
            db.add(lesson)
        summary = (
            f"Revised {len(revised)} section(s)"
            + (f"; {len(failed)} failed (provider hiccup — retry for those)" if failed else "")
            + "."
        )
        db.query(GenerationRun).filter(GenerationRun.id == UUID(run_id)).update({
            GenerationRun.status: GenerationRunStatus.generated,
            GenerationRun.finished_at: now,
            GenerationRun.result_summary: summary,
        })
        db.commit()
        logger.info("Lesson %s revised: %s", content_id, summary)
    finally:
        db.close()


@DBOS.workflow()
@tracing.traced("revise-lesson", content=tracing.AUTHORING,
                input=lambda content_id, run_id, instruction, *a, **k: {
                    "content_id": content_id, "run_id": run_id, "instruction": instruction},
                output=_trace_outcome, trace_seed=_run_seed)
def revise_lesson_workflow(content_id: str, run_id: str, instruction: str) -> None:
    """AI-revise every non-empty section with one instruction. Partial-failure
    friendly: sections revised before a provider outage are kept."""
    try:
        _start_run_step(content_id, run_id)
        plan = _revise_plan_step(content_id)
        title, topic, source, level = plan["title"], plan["topic"], plan["source"], plan["level"]

        revised, failed = [], []
        for s in plan["sections"]:
            new_content = _revise_section_step(s["label"], s["content"], instruction, title, topic, source)
            if new_content is None:
                failed.append(s["label"])
                continue
            score = _score_section_step(s["label"], new_content, title, level)
            _persist_revised_section_step(s["id"], new_content, score)
            revised.append(s["label"])
            # Checked per-section (tighter than generate/fill-gaps' per-batch checks) —
            # revise iterates one LLM call per section, often the longest-running of the
            # three workflows, so a cancel should not have to wait for every remaining
            # section to be revised first.
            _check_cancelled(run_id)

        if not revised:
            raise LLMUnavailableError(
                "The AI provider is unavailable (or no provider is configured) — nothing was changed."
            )

        _finish_revise_step(content_id, run_id, revised, failed)
    except Exception as exc:  # noqa: BLE001 - record failure, then surface to DBOS
        cancelled = isinstance(exc, GenerationCancelledError)
        if cancelled:
            logger.info("Lesson revise cancelled for %s", content_id)
        else:
            logger.exception("Lesson revise failed for %s: %s", content_id, exc)
        _fail_run_step(content_id, run_id, str(exc), was_cancelled=cancelled)
        _notify_failure_step(content_id, str(exc))
        raise


# ============================== Enqueue helpers ==============================
def _enqueue_run(
    db, lesson, *, kind: str, workflow_fn, extra_args: tuple = (), review_status: str = "skipped",
) -> GenerationRun:
    """Create a queued GenerationRun and durably enqueue a workflow. The DBOS
    workflow id is set equal to the run id for clean correlation + idempotency.
    `review_status` seeds the run's review lifecycle ("pending" when the
    workflow will run the independent review, else "skipped")."""
    attempt = (
        db.query(GenerationRun).filter(GenerationRun.lesson_id == lesson.id).count() + 1
    )
    run = GenerationRun(
        lesson_id=lesson.id,
        framework_id=lesson.framework_id,
        status=GenerationRunStatus.queued,
        kind=kind,
        attempt=attempt,
        review_status=review_status,
    )
    db.add(run)
    # Mirror the queued state on the lesson so existing UI/polling reflects it.
    lesson.generation_status = GenerationStatus.generating
    lesson.generation_error = None
    db.add(lesson)
    db.commit()
    db.refresh(run)

    run_id = str(run.id)
    try:
        with SetWorkflowID(run_id):
            generation_queue.enqueue(workflow_fn, str(lesson.id), run_id, *extra_args)
    except Exception as exc:
        # Enqueue failed (DBOS not launched / DB hiccup): without this rollback the
        # lesson stays "generating" forever with no workflow, and the status guard
        # on the generate endpoints blocks every retry.
        db.rollback()
        lesson.generation_status = GenerationStatus.failed
        lesson.generation_error = f"Could not enqueue {kind}: {exc}"[:1000]
        run.status = GenerationRunStatus.failed
        run.error = str(exc)[:1000]
        db.add(lesson)
        db.add(run)
        db.commit()
        raise

    run.workflow_id = run_id
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def enqueue_lesson_generation(db, lesson, *, run_review: bool = True,
                              sections_only: bool = False) -> GenerationRun:
    return _enqueue_run(
        db, lesson, kind="generate", workflow_fn=generate_lesson_workflow,
        extra_args=(run_review, sections_only), review_status="pending" if run_review else "skipped",
    )


def enqueue_fill_gaps(db, lesson, *, run_review: bool = True) -> GenerationRun:
    return _enqueue_run(
        db, lesson, kind="fill_gaps", workflow_fn=fill_gaps_workflow,
        extra_args=(run_review,), review_status="pending" if run_review else "skipped",
    )


def enqueue_lesson_revise(db, lesson, instruction: str) -> GenerationRun:
    return _enqueue_run(db, lesson, kind="revise", workflow_fn=revise_lesson_workflow, extra_args=(instruction,))
