# Praxis924 — P1: AI Sources combinations (3.4, 3.5, 3.6) + P2 (3.9).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# 3.4 includes the regression test for a REAL bug found during this pass: with platform
# research ON and a ready research pack present, standard (use_research=False) generation's
# BASE retrieval was silently pulling research-pack chunks into lesson_citations with
# method="research" — see `_excluded_source_ids`'s `allow_research` parameter
# (services/datasource_service.py) for the fix.

import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.database import Base
from app.domains.curriculum.models.content import ContentChunk, ContentItem, ContentStatus, DataSource, DataSourceStatus, Domain, Framework, GenerationRun, GenerationRunStatus, GenerationStatus, LessonCitation, LessonLevel, Technology
from app.domains.curriculum.workflows import generation_workflow as gw
from app.domains.curriculum.services.datasource_service import retrieve_chunks
from app.domains.curriculum.services.research_control import set_platform_setting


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


def _framework(db):
    sfx = uuid.uuid4().hex[:8]
    tech = Technology(name="SrcT", slug=f"src-tech-{sfx}")
    db.add(tech)
    db.flush()
    dom = Domain(technology_id=tech.id, name="SrcD", slug=f"src-dom-{sfx}", kind="core")
    db.add(dom)
    db.flush()
    fw = Framework(domain_id=dom.id, name="SrcP", slug=f"src-path-{sfx}", order_index=0)
    db.add(fw)
    db.commit()
    return fw


def _lesson(db, fw, *, raw_content="objective: widgets", **kw):
    sfx = uuid.uuid4().hex[:8]
    lesson = ContentItem(
        framework_id=fw.id, title="Widgets", slug=f"src-lesson-{sfx}", topic="widgets",
        level=LessonLevel.basic, order_index=0, content_format="text",
        raw_content=raw_content, status=ContentStatus.draft,
        generation_status=GenerationStatus.generating, **kw,
    )
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson


def _run_row(db, lesson):
    run = GenerationRun(
        lesson_id=lesson.id, framework_id=lesson.framework_id,
        status=GenerationRunStatus.queued, kind="generate", attempt=1, review_status="skipped",
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def _upload_chunk(db, fw, text="Widgets use the widget_id parameter."):
    ds = DataSource(framework_id=fw.id, name="upload-ds", kind="upload",
                     status=DataSourceStatus.ready, embedded=False, chunk_count=1)
    db.add(ds)
    db.flush()
    db.add(ContentChunk(data_source_id=ds.id, framework_id=fw.id, text=text, order_index=0))
    db.commit()
    return ds


def _research_chunk(db, fw, *, status=DataSourceStatus.ready, is_disabled=False,
                     text="Research widgets content about widgets configuration and the widget_id parameter."):
    ds = DataSource(framework_id=fw.id, name="research-ds", kind="research", status=status,
                     is_disabled=is_disabled, embedded=False, chunk_count=1, trust_tier=90,
                     pinned_version="1.0", license="MIT")
    db.add(ds)
    db.flush()
    db.add(ContentChunk(data_source_id=ds.id, framework_id=fw.id, text=text,
                         order_index=0, trust_tier=90))
    db.commit()
    return ds


# ── 3.4: both present — no silent double-grounding ──────────────────────────────────────────

def test_standard_generation_never_cites_research_pack_even_when_platform_research_is_on(
    workflow_db, monkeypatch,
):
    """THE BUG: platform research ON + a ready pack present used to leak research-pack chunks
    into a use_research=False lesson's citations. Regression test for the fix."""
    monkeypatch.setattr(settings, "DISABLE_LLM", True, raising=False)
    db = workflow_db
    set_platform_setting(db, True)
    db.commit()
    fw = _framework(db)
    _upload_chunk(db, fw)
    _research_chunk(db, fw)
    lesson = _lesson(db, fw, use_research=False)
    run = _run_row(db, lesson)

    gw.generate_lesson_workflow.__wrapped__(str(lesson.id), str(run.id), run_review=False)

    citations = db.query(LessonCitation).filter(LessonCitation.lesson_id == lesson.id).all()
    methods = {c.method for c in citations}
    assert "research" not in methods, (
        "a standard (use_research=False) generation must NEVER cite the research pack, "
        "regardless of platform research state — this is the exact 'claims a grounding it "
        "never had' failure G7/G8 fixed at the API layer, recurring at the retrieval layer"
    )
    assert any(c.source_name == "upload-ds" for c in citations), (
        "the upload source must still ground the lesson — this fix must not also break the "
        "legitimate, always-allowed upload retrieval path"
    )


def test_direct_retrieval_excludes_research_when_allow_research_is_false(workflow_db):
    """Narrower unit-level proof of the same fix, independent of the full workflow."""
    db = workflow_db
    set_platform_setting(db, True)
    db.commit()
    fw = _framework(db)
    upload_ds = _upload_chunk(db, fw)
    _research_chunk(db, fw)

    result = retrieve_chunks(db, fw.id, "Widgets widgets", k=6, allow_research=False)
    assert all(r["chunk"].data_source_id == upload_ds.id for r in result)
    assert all(r["method"] != "research" for r in result)


def test_direct_retrieval_still_includes_research_when_allow_research_is_true(workflow_db):
    """The other half of the fix: the per-consumer research path (which legitimately has
    per-lesson research context) must be completely unaffected — same call, default arg."""
    db = workflow_db
    set_platform_setting(db, True)
    db.commit()
    fw = _framework(db)
    research_ds = _research_chunk(db, fw)
    _upload_chunk(db, fw)

    result = retrieve_chunks(db, fw.id, "Widgets widgets", k=6)  # allow_research defaults True
    assert any(r["chunk"].data_source_id == research_ds.id for r in result)
    assert any(r["method"] == "research" for r in result)


def test_research_still_excluded_when_platform_research_is_off_regardless_of_allow_research(
    workflow_db,
):
    """The existing platform-kill-switch behavior (7.2/7.3-adjacent) must be unaffected by
    this change — allow_research=True does not mean "always include", it means "apply the
    normal platform-state-based rule" rather than "always exclude"."""
    db = workflow_db
    set_platform_setting(db, False)  # platform research OFF
    db.commit()
    fw = _framework(db)
    _research_chunk(db, fw)
    _upload_chunk(db, fw)

    result = retrieve_chunks(db, fw.id, "Widgets widgets", k=6)  # allow_research=True (default)
    assert all(r["method"] != "research" for r in result), (
        "platform research OFF must still exclude every research pack, exactly as before "
        "this fix — allow_research=True restores the EXISTING platform-state rule, it does "
        "not bypass it"
    )


# ── 3.5: upload mid-indexing does not block generation, but is worth documenting ────────────

def test_upload_still_indexing_does_not_crash_generation(workflow_db, monkeypatch):
    """DOCUMENTED BEHAVIOR, not a bug fixed here: `framework_has_data`/`retrieve_chunks` key
    off ContentChunk EXISTENCE, not `DataSource.status`. Chunks are stored in one commit
    BEFORE embedding starts (services/datasource_service.py:index_data_source, "Store chunks
    first — keyword retrieval works even if embedding fails") — so a chunk that exists while
    its DataSource is still `indexing` is already fully valid, keyword-searchable text; only
    its embedding is pending. This test asserts the ACTUAL (intentional, commented-in-code)
    behavior: generation does not crash and does not refuse just because status != ready.
    Whether this transient window is product-desirable is a separate call — see the final
    test-plan report for this session, not a defect fixed here."""
    monkeypatch.setattr(settings, "DISABLE_LLM", True, raising=False)
    db = workflow_db
    fw = _framework(db)
    ds = DataSource(framework_id=fw.id, name="indexing-ds", kind="upload",
                     status=DataSourceStatus.indexing, embedded=False, chunk_count=1)
    db.add(ds)
    db.flush()
    db.add(ContentChunk(data_source_id=ds.id, framework_id=fw.id,
                         text="Widgets use the widget_id parameter.", order_index=0))
    db.commit()
    lesson = _lesson(db, fw)
    run = _run_row(db, lesson)

    gw.generate_lesson_workflow.__wrapped__(str(lesson.id), str(run.id), run_review=False)

    db.refresh(lesson)
    assert lesson.generation_status == GenerationStatus.generated


# ── 3.6: upload failed — falls back to raw_content, no crash ────────────────────────────────

def test_upload_failed_with_no_chunks_falls_back_to_raw_content(workflow_db, monkeypatch):
    """The common real failure (bad JSON) never gets past parsing, so zero chunks are ever
    committed — `framework_has_data` correctly reports False and generation uses raw_content."""
    monkeypatch.setattr(settings, "DISABLE_LLM", True, raising=False)
    db = workflow_db
    fw = _framework(db)
    db.add(DataSource(framework_id=fw.id, name="failed-ds", kind="upload",
                       status=DataSourceStatus.failed, embedded=False, chunk_count=0,
                       error="Invalid JSON"))
    db.commit()
    lesson = _lesson(db, fw, raw_content="objective: fallback works")
    run = _run_row(db, lesson)

    gw.generate_lesson_workflow.__wrapped__(str(lesson.id), str(run.id), run_review=False)

    db.refresh(lesson)
    assert lesson.generation_status == GenerationStatus.generated
    citations = db.query(LessonCitation).filter(LessonCitation.lesson_id == lesson.id).all()
    assert citations == []  # no chunks existed, so nothing was retrieved or cited


# ── 3.9 (P2): a stale pack is still usable ───────────────────────────────────────────────────

def test_stale_research_pack_is_still_usable_not_excluded(workflow_db):
    """Fail-open on staleness per design: stale evidence is down-ranked (composite_rank), not
    made unusable — a lesson grounded in slightly outdated docs beats a 200-char seed."""
    db = workflow_db
    set_platform_setting(db, True)
    db.commit()
    fw = _framework(db)
    ds = _research_chunk(db, fw)
    ds.is_stale = True
    db.add(ds)
    db.commit()

    result = retrieve_chunks(db, fw.id, "Widgets widgets", k=6)
    assert any(r["chunk"].data_source_id == ds.id for r in result), (
        "a stale pack must still be retrievable — staleness is a ranking penalty, not an "
        "exclusion (that would make it indistinguishable from a disabled pack)"
    )
