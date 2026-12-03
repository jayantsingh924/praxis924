# Praxis924 — P1: standard (non-research) generation edge cases (1.2, 1.4, 1.5).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Same technique as test_generation_provider_outage_rerunnable.py: the real
# `generate_lesson_workflow` body, called via `.__wrapped__` to bypass DBOS's own launched-runtime
# requirement (unrelated to the behavior under test), against an isolated SQLite engine with
# `generation_workflow.SessionLocal` monkeypatched to it.

import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.database import Base
from app.domains.curriculum.models.content import ContentChunk, ContentItem, ContentStatus, DataSource, DataSourceStatus, Domain, Framework, GenerationRun, GenerationRunStatus, GenerationStatus, LessonCitation, LessonLevel, LessonSection, Technology
from app.domains.curriculum.workflows import generation_workflow as gw
from app.integrations.ai.llm_service import llm_service


@pytest.fixture
def workflow_db(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    monkeypatch.setattr(gw, "SessionLocal", factory)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _seed_lesson(db, *, raw_content="objective: prove standard generation edges") -> ContentItem:
    sfx = uuid.uuid4().hex[:8]
    tech = Technology(name="StdT", slug=f"std-tech-{sfx}")
    db.add(tech)
    db.flush()
    dom = Domain(technology_id=tech.id, name="StdD", slug=f"std-dom-{sfx}", kind="core")
    db.add(dom)
    db.flush()
    fw = Framework(domain_id=dom.id, name="StdP", slug=f"std-path-{sfx}", order_index=0)
    db.add(fw)
    db.commit()
    lesson = ContentItem(
        framework_id=fw.id, title="Std lesson", slug=f"std-lesson-{sfx}", topic="t",
        level=LessonLevel.basic, order_index=0, content_format="text",
        raw_content=raw_content, status=ContentStatus.draft,
        generation_status=GenerationStatus.generating,
    )
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson


def _run_row(db, lesson) -> GenerationRun:
    run = GenerationRun(
        lesson_id=lesson.id, framework_id=lesson.framework_id,
        status=GenerationRunStatus.queued, kind="generate", attempt=1, review_status="skipped",
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def _call_workflow(lesson, run, **kw):
    return gw.generate_lesson_workflow.__wrapped__(str(lesson.id), str(run.id), **kw)


# ── 1.2: no LLM key configured (dev fallback) ───────────────────────────────────────────────

def test_dev_fallback_mode_generates_deterministic_placeholder_without_crashing(
    workflow_db, monkeypatch,
):
    """The FULL real pipeline (no stubbed section/exercise generation) with the LLM kill switch
    engaged — `settings.DISABLE_LLM=True` is the documented, deterministic way to force
    `llm_service.available=False` without touching individual provider keys. Proves the whole
    lesson still reaches `generated` with real placeholder content, not a crash."""
    monkeypatch.setattr(settings, "DISABLE_LLM", True, raising=False)
    db = workflow_db
    lesson = _seed_lesson(db)
    run = _run_row(db, lesson)

    _call_workflow(lesson, run, run_review=False)

    db.refresh(lesson)
    db.refresh(run)
    assert lesson.generation_status == GenerationStatus.generated
    assert run.status == GenerationRunStatus.generated

    sections = db.query(LessonSection).filter(LessonSection.lesson_id == lesson.id).all()
    assert len(sections) == 4
    for s in sections:
        assert "Configure HF_TOKEN for AI-authored content." in s.content, (
            "dev-fallback content must be the documented deterministic placeholder, not empty "
            "or crash-produced content"
        )


# ── 1.4: upload dataset grounds via retrieval, never labelled "research" ───────────────────

def test_upload_dataset_grounds_generation_and_is_never_labelled_research(workflow_db, monkeypatch):
    """No research pack, no embeddings service available (matches the test env — no HF_TOKEN) —
    retrieval falls through to the KEYWORD path, which is fully SQLite-compatible (no pgvector
    operators involved). Proves an admin upload can ground a lesson and its citations are
    method='keyword'/'fallback', never 'research' — the exact confusion G7/G8 existed to
    prevent, just for the other source kind."""
    monkeypatch.setattr(settings, "DISABLE_LLM", True, raising=False)  # keep it zero-cost
    db = workflow_db
    lesson = _seed_lesson(db, raw_content="objective: widgets")
    ds = DataSource(
        framework_id=lesson.framework_id, name="uploaded-docs", kind="upload",
        status=DataSourceStatus.ready, embedded=True, chunk_count=1,
    )
    db.add(ds)
    db.flush()
    db.add(ContentChunk(
        data_source_id=ds.id, framework_id=lesson.framework_id,
        text="Widgets are configured via the WidgetConfig class and a widget_id parameter.",
        order_index=0,
    ))
    db.commit()
    run = _run_row(db, lesson)

    _call_workflow(lesson, run, run_review=False)

    db.refresh(lesson)
    assert lesson.generation_status == GenerationStatus.generated
    citations = db.query(LessonCitation).filter(LessonCitation.lesson_id == lesson.id).all()
    assert citations, "an upload with matching content should have produced at least one citation"
    for c in citations:
        assert c.method in ("keyword", "fallback", "vector"), c.method
        assert c.method != "research", (
            "an admin upload must never be mislabelled as research-grounded — that is exactly "
            "the confusion the research provenance work (G7/G8) exists to prevent"
        )


# ── 1.5: MAX_SOURCE_CHARS cap is respected ──────────────────────────────────────────────────

def test_max_source_chars_caps_a_large_raw_content_seed(workflow_db, monkeypatch):
    """A raw_content far larger than the cap must be truncated before it ever reaches a
    prompt — asserted by capturing what `_gen_section_step` actually receives as `source`."""
    from app.domains.curriculum.services.content_generation import MAX_SOURCE_CHARS
    monkeypatch.setattr(settings, "DISABLE_LLM", True, raising=False)
    db = workflow_db
    huge = "X" * (MAX_SOURCE_CHARS * 3)
    lesson = _seed_lesson(db, raw_content=f"objective: huge source\n{huge}")
    run = _run_row(db, lesson)

    seen_sources = []
    real_gen_section_step = gw._gen_section_step
    def _spy(label, instructions, title, topic, source, level, previously_written,
             exclusions, pinned_version, section_evidence, existing_visuals=None):
        seen_sources.append(source)
        return real_gen_section_step(label, instructions, title, topic, source, level,
                                     previously_written, exclusions, pinned_version,
                                     section_evidence, existing_visuals)
    monkeypatch.setattr(gw, "_gen_section_step", _spy)

    _call_workflow(lesson, run, run_review=False)

    assert seen_sources, "the spy should have observed at least one section call"
    for source in seen_sources:
        assert len(source) <= MAX_SOURCE_CHARS, (
            f"source of length {len(source)} exceeds MAX_SOURCE_CHARS={MAX_SOURCE_CHARS} — "
            "an uncapped source blows the token-per-minute budget on every prompt it's sent in"
        )
