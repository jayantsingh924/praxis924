# Praxis924 — harden-forward-content-promotion, §2: research-generated content moves through
# the REAL apply_push/apply_pull mechanism (not the raw export/import functions tested by
# test_import_export_p1.py) exactly like standard content, minus provenance (F2, deferred).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Zero LLM/provider calls: these tests operate on already-generated DB rows (fixtures), no
# generation call is made anywhere in this file.

import json
import uuid

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, GenerationStatus, LessonCitation, LessonLevel, LessonSection, SectionType, Technology
from app.domains.curriculum.services import content_sync
from app.domains.curriculum.services.lesson_revisions import save_draft

TECH, DOM, PATH = "t-research-promo", "d-research-promo", "p1"


def _target_db():
    """A SEPARATE, genuinely different database — simulates production, matching design D9's
    requirement that the round-trip prove something about crossing environments."""
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _seed_lesson(db, slug, *, use_research, content="Research-grounded prose."):
    sfx = uuid.uuid4().hex[:6]
    tech = db.query(Technology).filter(Technology.slug == TECH).first()
    if not tech:
        tech = Technology(name="T", slug=TECH)
        db.add(tech)
        db.flush()
    dom = db.query(Domain).filter(Domain.slug == DOM).first()
    if not dom:
        dom = Domain(technology_id=tech.id, name="D", slug=DOM, kind="core")
        db.add(dom)
        db.flush()
    fw = db.query(Framework).filter(Framework.slug == PATH, Framework.domain_id == dom.id).first()
    if not fw:
        fw = Framework(domain_id=dom.id, name="P1", slug=PATH, order_index=0)
        db.add(fw)
        db.flush()
    lesson = ContentItem(
        framework_id=fw.id, title=slug.title(), slug=slug, topic="research provenance",
        level=LessonLevel.basic, order_index=0, content_format="text",
        raw_content=f"path: P1\nlesson: {slug}\ntopic: t\nobjective: o\nexclusions: ",
        status=ContentStatus.published, generation_status=GenerationStatus.generated,
        use_research=use_research,
    )
    db.add(lesson)
    db.flush()
    db.add(LessonSection(lesson_id=lesson.id, section_type=SectionType.main_explanation,
                         order_index=0, content=content, score=9, rounds=0))
    db.add(Exercise(lesson_id=lesson.id, slot_key="mcq.std.01", exercise_type=ExerciseType.mcq,
                    order_index=0, question=f"q {slug}", options=json.dumps(["a", "b"]),
                    answer="a", solution="s"))
    if use_research:
        db.add(LessonCitation(lesson_id=lesson.id, source_name="official-docs",
                              snippet="evidence", method="research", composite_rank=0.9, score=0.7))
    db.commit()
    db.refresh(lesson)
    return lesson, fw


def _push_all(db, fw, tmp_path, slugs):
    keys = [f"{fw.slug}/{s}" for s in slugs]
    return content_sync.apply_push(db, f"{TECH}/{DOM}", keys, pool_dir=str(tmp_path))


# ── 2.3: prose survives, provenance does not (through apply_push/apply_pull specifically) ───

def test_research_lesson_prose_survives_push_pull_provenance_does_not(db_session, tmp_path):
    lesson, fw = _seed_lesson(db_session, "research-l1", use_research=True)
    res = _push_all(db_session, fw, tmp_path, ["research-l1"])
    assert res["ok"] and res["verification"]["verified"]

    for target in _target_db():
        pull_res = content_sync.apply_pull(
            target, f"{TECH}/{DOM}", [f"{PATH}/research-l1"], pool_dir=str(tmp_path))
        assert pull_res["ok"] and pull_res["verification"]["verified"]

        imported = target.query(ContentItem).filter(ContentItem.slug == "research-l1").first()
        assert imported is not None
        sections = target.query(LessonSection).filter(
            LessonSection.lesson_id == imported.id).all()
        assert any(s.content == "Research-grounded prose." for s in sections), (
            "prose must survive the round-trip byte-identical"
        )
        citations = target.query(LessonCitation).filter(
            LessonCitation.lesson_id == imported.id).all()
        assert citations == [], (
            "KNOWN LIMITATION (F2, not fixed here): citations must not survive push/pull. "
            "If this assertion ever fails because citations appear, F2 has been implemented — "
            "update this test deliberately, don't just delete the assertion"
        )
        assert imported.use_research is not True


# ── 2.4: an open, unpublished draft's content never leaks into the push ─────────────────────

def test_open_draft_content_is_excluded_from_push(db_session, tmp_path):
    """A lesson with a research-grounded regeneration sitting in an unpublished draft must push
    only its LIVE content — matches design D4 / ccss-v3-research-provenance §5's publish-then-push
    rule. Regression guard: protects this from silently changing if F2 is implemented later
    without re-checking this path."""
    lesson, fw = _seed_lesson(db_session, "research-l2", use_research=False,
                              content="Live, published prose.")
    save_draft(
        db_session, lesson.id,
        sections=[{"section_type": "main_explanation", "order_index": 0,
                   "content": "DRAFT: not-yet-published research prose.", "score": 9, "rounds": 0}],
        note="proposed by AI — not published",
    )
    db_session.commit()

    res = _push_all(db_session, fw, tmp_path, ["research-l2"])
    assert res["ok"]

    import os
    with open(os.path.join(str(tmp_path), TECH, DOM, "sections.json"), encoding="utf-8") as f:
        sections = json.load(f)
    pushed_texts = [s["content"] for s in sections[PATH]["research-l2"]]
    assert "Live, published prose." in pushed_texts
    assert "DRAFT: not-yet-published research prose." not in pushed_texts, (
        "an open, unpublished draft's content must never appear in a push — only live content"
    )


# ── 2.5: a mixed standard + research batch pushes without cross-contamination ───────────────

def test_mixed_standard_and_research_batch_pushes_cleanly(db_session, tmp_path):
    std_lesson, fw = _seed_lesson(db_session, "std-l1", use_research=False,
                                  content="Standard prose.")
    res_lesson, _ = _seed_lesson(db_session, "research-l3", use_research=True,
                                 content="Research prose.")

    res = _push_all(db_session, fw, tmp_path, ["std-l1", "research-l3"])
    assert res["ok"] and res["verification"]["verified"]

    import os
    with open(os.path.join(str(tmp_path), TECH, DOM, "lessons.json"), encoding="utf-8") as f:
        raw = f.read()
    for forbidden in ("citation", "use_research", "composite_rank", "trust_tier"):
        assert forbidden not in raw, f"pool JSON must carry zero provenance keys ({forbidden} found)"

    with open(os.path.join(str(tmp_path), TECH, DOM, "sections.json"), encoding="utf-8") as f:
        sections = json.load(f)
    assert any(s["content"] == "Standard prose." for s in sections[PATH]["std-l1"])
    assert any(s["content"] == "Research prose." for s in sections[PATH]["research-l3"])

    d = content_sync.diff_scope(db_session, TECH, DOM, pool_dir=str(tmp_path))
    assert not any(a["slug"] in ("std-l1", "research-l3") for a in d["artifacts"]), (
        "both lessons must converge to in_sync, neither push affecting the other's content"
    )
