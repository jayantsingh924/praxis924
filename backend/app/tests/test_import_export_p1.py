# Praxis924 — P1 10.2/10.4: import/export boundary.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# 10.2 is a KNOWN LIMITATION (F2, docs/plans/f2-research-provenance-pool-investigation.md),
# explicitly NOT being fixed in this pass. This test asserts the CURRENT documented behavior
# (content survives, provenance does not) so a future accidental change is caught either way —
# whether it silently starts leaking provenance into the pool (re-keying every lesson's hash,
# per F2's own finding) or breaks the content round-trip itself.
#
# 10.4 confirms SEED_POOL_DIR's startup seeding is unaffected by the F3 legacy-route
# deprecation — same legacy `pool_service.import_pool` function, called directly, not through
# any of the four now-410'd HTTP routes.

import json
import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, GenerationStatus, LessonCitation, LessonLevel, LessonSection, SectionType, Technology
from app.scripts import export_content_pool as export_mod
from app.scripts.import_content_pool import import_content_pool


@pytest.fixture
def source_db(monkeypatch):
    """The 'authoring' DB that export() reads from — export uses the module-global
    SessionLocal (it's a standalone script, not request-scoped), so it must be monkeypatched
    the same way generation_workflow's steps are in other test files."""
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    monkeypatch.setattr(export_mod, "SessionLocal", factory)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def target_db():
    """A SEPARATE, genuinely different database — simulates "a different environment" for
    the import side, which is the actual scenario F2 describes (authoring DB -> pool ->
    production DB, two distinct databases)."""
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _seed_research_grounded_lesson(db, *, tech_slug, dom_slug):
    tech = Technology(name="F2T", slug=tech_slug)
    db.add(tech)
    db.flush()
    dom = Domain(technology_id=tech.id, name="F2D", slug=dom_slug, kind="core")
    db.add(dom)
    db.flush()
    fw = Framework(domain_id=dom.id, name="F2P", slug="f2-path", order_index=0)
    db.add(fw)
    db.flush()
    lesson = ContentItem(
        framework_id=fw.id, title="F2 Lesson", slug="f2-lesson", topic="research provenance",
        level=LessonLevel.basic, order_index=0, content_format="text",
        raw_content="objective: research provenance", status=ContentStatus.published,
        generation_status=GenerationStatus.generated, use_research=True,
    )
    db.add(lesson)
    db.flush()
    db.add(LessonSection(lesson_id=lesson.id, section_type=SectionType.main_explanation,
                         order_index=0, content="Research-grounded prose.", score=9, rounds=0))
    db.add(Exercise(lesson_id=lesson.id, slot_key="mcq.std.01", exercise_type=ExerciseType.mcq,
                    order_index=0, question="q", options=json.dumps(["a", "b"]),
                    answer="a", solution="s"))
    db.add(LessonCitation(lesson_id=lesson.id, source_name="official-docs", snippet="evidence",
                          method="research", composite_rank=0.9, score=0.7))
    db.commit()
    return lesson, tech, dom


def test_research_provenance_does_not_survive_export_import_round_trip(
    source_db, target_db, tmp_path,
):
    """Documents the CURRENT F2 finding as a pinned regression: content crosses the pool
    boundary, provenance does not. NOT a fix — asserting existing, documented behavior."""
    sfx = uuid.uuid4().hex[:6]
    tech_slug, dom_slug = f"f2-tech-{sfx}", f"f2-dom-{sfx}"
    lesson, tech, dom = _seed_research_grounded_lesson(source_db, tech_slug=tech_slug, dom_slug=dom_slug)
    assert source_db.query(LessonCitation).filter(LessonCitation.lesson_id == lesson.id).count() == 1

    pool_root = str(tmp_path)
    export_mod.export(tech_slug, dom_slug, pool_root)

    # The exported JSON itself must carry zero provenance keys (matches the audit's own grep).
    import os
    pool_dir = os.path.join(pool_root, tech_slug, dom_slug)
    for fname in ("lessons.json", "sections.json", "exercises.json"):
        with open(os.path.join(pool_dir, fname), encoding="utf-8") as f:
            raw = f.read()
        for forbidden in ("citation", "use_research", "composite_rank", "trust_tier", "data_source_id"):
            assert forbidden not in raw, f"{fname} must carry zero provenance keys (F2)"

    stats = import_content_pool(target_db, pool_dir, status="draft")
    assert stats.get("lessons", 0) >= 1

    imported_lesson = (
        target_db.query(ContentItem)
        .filter(ContentItem.slug == "f2-lesson")
        .first()
    )
    assert imported_lesson is not None, "content itself must survive the round-trip"
    sections = target_db.query(LessonSection).filter(
        LessonSection.lesson_id == imported_lesson.id
    ).all()
    assert any(s.content == "Research-grounded prose." for s in sections), (
        "the PROSE must survive — F2 is about provenance metadata, not content"
    )

    citations = target_db.query(LessonCitation).filter(
        LessonCitation.lesson_id == imported_lesson.id
    ).all()
    assert citations == [], (
        "KNOWN LIMITATION (F2, not fixed here): citations do not survive the pool round-trip. "
        "If this assertion ever fails because citations DO appear, that means F2 has been "
        "implemented — update this test deliberately, don't just delete the assertion"
    )
    # use_research is a plain DB column, never serialized either.
    assert imported_lesson.use_research is not True, (
        "use_research must not silently resurrect as True on the imported side — "
        "serialize_db_lesson never includes it (F2)"
    )


# ── 10.4: SEED_POOL_DIR unaffected by the F3 legacy-route deprecation ───────────────────────

def test_seed_pool_dir_startup_seeding_uses_the_legacy_importer_directly():
    """Structural check: main.py's startup seeding calls `pool_service.import_pool` directly
    — the same function the deprecated legacy HTTP routes used — never touching any of the
    now-410'd /admin/pool/* routes. F3 only retired the HTTP surface."""
    import inspect
    from app import main as main_mod
    src = inspect.getsource(main_mod)
    assert "from app.domains.curriculum.services.pool_service import import_pool" in src
    assert "import_pool(db, settings.SEED_POOL_DIR)" in src


def test_seed_pool_dir_default_is_empty_string_disabling_it():
    from app.core.config import settings
    assert settings.SEED_POOL_DIR == ""
