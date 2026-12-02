# Praxis924 — G7: citations obey the draft-first rule, exactly like sections and exercises.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The bug this pins (found 2026-08-13): `_persist_sections_step` and `_persist_exercises_step`
# checked `lesson_is_published()`, but `_ground_source_step` and `_append_citations_step` did not.
# On a PUBLISHED lesson the prose stayed put while the citations were written live — and citations
# are LEARNER-FACING (`ContentLearnerOut.citations`, via the `ContentItem.citations` relationship).
# So a research run silently re-attributed a published lesson's Sources list to documentation that
# grounded prose the learner could not yet read, and flipped `/provenance` to RESEARCH GROUNDED.
#
# BOTH directions are asserted. A published lesson must propose; an UNPUBLISHED one must still write
# through — a conditional tested only in the direction that motivated it is how it quietly stops
# applying to everyone else.

import json

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, GenerationStatus, LessonCitation, LessonLevel, LessonSection, SectionType, Technology
from app.domains.curriculum.services import lesson_revisions


def _lesson(db, *, published: bool, slug="g7-lesson"):
    tech = Technology(name="G7T", slug=f"g7-tech-{slug}")
    db.add(tech)
    db.flush()
    dom = Domain(technology_id=tech.id, name="G7D", slug=f"g7-dom-{slug}", kind="core")
    db.add(dom)
    db.flush()
    fw = Framework(domain_id=dom.id, name="G7P", slug=f"g7-path-{slug}", order_index=0)
    db.add(fw)
    db.flush()
    item = ContentItem(
        framework_id=fw.id, title="G7", slug=slug, topic="t", level=LessonLevel.basic,
        order_index=0, content_format="text", raw_content="objective: o",
        status=ContentStatus.published if published else ContentStatus.draft,
        generation_status=GenerationStatus.generated,
    )
    db.add(item)
    db.flush()
    db.add(LessonSection(lesson_id=item.id, section_type=SectionType.main_explanation,
                         order_index=0, content="LIVE PROSE", score=8, rounds=0))
    db.add(Exercise(lesson_id=item.id, slot_key="mcq.std.01", exercise_type=ExerciseType.mcq,
                    order_index=0, question="q", options=json.dumps(["a", "b"]),
                    answer="a", solution="s"))
    db.commit()
    return item


def _live_citation(db, lesson_id, *, name="live-source", method="vector", order=0):
    row = LessonCitation(
        lesson_id=lesson_id, source_name=name, snippet="live snippet",
        score=0.5, method=method, order_index=order,
    )
    db.add(row)
    db.commit()
    return row


def _live(db, lesson_id):
    return db.query(LessonCitation).filter(LessonCitation.lesson_id == lesson_id).all()


# ── The draft path (published lessons) ────────────────────────────────────────────────────

def test_published_lesson_keeps_its_live_sources_and_gets_a_draft(db_session):
    lesson = _lesson(db_session, published=True, slug="pub")
    _live_citation(db_session, lesson.id, name="approved-source")

    lesson_revisions.save_draft(
        db_session, lesson.id, sections=[{"section_type": "main_explanation", "content": "NEW",
                                          "score": 9, "rounds": 0, "order_index": 0}],
        citations=[{"chunk_id": None, "source_name": "research:FastAPI@0.115",
                    "snippet": "evidence", "score": 0.6, "composite_rank": 0.9,
                    "method": "research", "order_index": 0}],
    )

    live = _live(db_session, lesson.id)
    assert len(live) == 1 and live[0].source_name == "approved-source", \
        "a proposal must not touch the Sources list learners are reading"
    draft = lesson_revisions.get_open_draft(db_session, lesson.id)
    assert draft is not None and draft.citation_count == 1
    assert draft.citations[0]["method"] == "research"


def test_publishing_the_draft_makes_its_citations_live(db_session):
    lesson = _lesson(db_session, published=True, slug="publish")
    _live_citation(db_session, lesson.id, name="old-source")
    draft = lesson_revisions.save_draft(
        db_session, lesson.id, sections=[{"section_type": "main_explanation", "content": "NEW",
                                          "score": 9, "rounds": 0, "order_index": 0}],
        citations=[{"chunk_id": None, "source_name": "research:pack", "snippet": "e",
                    "score": 0.6, "composite_rank": 0.9, "method": "research", "order_index": 0}],
    )
    lesson_revisions.publish_draft(db_session, lesson.id, draft.id)

    live = _live(db_session, lesson.id)
    assert [c.source_name for c in live] == ["research:pack"]
    assert live[0].method == "research"


def test_a_draft_that_proposes_no_citations_leaves_the_live_list_alone(db_session):
    """Only-sections generation (or fill-gaps) must not clear a lesson's Sources on publish:
    `citations=None` means "nothing to say", not "there are none"."""
    lesson = _lesson(db_session, published=True, slug="nocit")
    _live_citation(db_session, lesson.id, name="keep-me")
    draft = lesson_revisions.save_draft(
        db_session, lesson.id, sections=[{"section_type": "main_explanation", "content": "NEW",
                                          "score": 9, "rounds": 0, "order_index": 0}],
    )
    assert draft.citations is None and draft.citation_count is None
    lesson_revisions.publish_draft(db_session, lesson.id, draft.id)
    assert [c.source_name for c in _live(db_session, lesson.id)] == ["keep-me"]


def test_separate_steps_accumulate_citations_on_one_draft(db_session):
    """Sections, exercises and citations arrive from three DBOS steps. A later step that carries no
    citations must not drop the ones an earlier step proposed."""
    lesson = _lesson(db_session, published=True, slug="carry")
    lesson_revisions.save_draft(
        db_session, lesson.id, sections=[],
        citations=[{"chunk_id": "c1", "snippet": "e1", "method": "research", "order_index": 0}],
    )
    lesson_revisions.save_draft(          # the sections step — no citations argument
        db_session, lesson.id,
        sections=[{"section_type": "summary", "content": "S", "score": 8, "rounds": 0,
                   "order_index": 3}],
    )
    draft = lesson_revisions.get_open_draft(db_session, lesson.id)
    assert draft.citation_count == 1, "the earlier step's citations were dropped"
    assert draft.sections[0]["section_type"] == "summary"


# ── The write-through path (unpublished lessons) — unchanged behaviour ─────────────────────

def test_unpublished_lesson_still_writes_citations_live(db_session):
    """The other direction of the conditional: an unpublished lesson has no audience, so a draft
    there would be ceremony without a reader. `apply_citations` is the shared write path."""
    lesson = _lesson(db_session, published=False, slug="unpub")
    assert lesson_revisions.lesson_is_published(db_session, lesson.id) is False
    n = lesson_revisions.apply_citations(db_session, lesson.id, [
        {"chunk_id": None, "source_name": "s1", "snippet": "e", "method": "research",
         "order_index": 0},
    ])
    db_session.commit()
    assert n == 1
    assert [c.source_name for c in _live(db_session, lesson.id)] == ["s1"]


# ── Restore fidelity: sources move with the prose they describe ────────────────────────────

def test_snapshot_captures_live_citations(db_session):
    lesson = _lesson(db_session, published=False, slug="snap")
    _live_citation(db_session, lesson.id, name="snapshot-me", method="research")
    rev = lesson_revisions.snapshot_lesson(db_session, lesson.id, reason="regenerate")
    db_session.commit()
    assert rev is not None
    assert rev.citation_count == 1 and rev.citations[0]["source_name"] == "snapshot-me"


def test_restoring_a_pre_g7_revision_does_not_wipe_sources(db_session):
    """`citations = NULL` means "this revision recorded none" — every row written before the column
    existed. Restoring one must leave the live Sources list alone; a NOT NULL `[]` default would
    have made every historical restore silently erase them."""
    lesson = _lesson(db_session, published=False, slug="prег7".replace("г", "g"))
    rev = lesson_revisions.snapshot_lesson(db_session, lesson.id, reason="regenerate")
    db_session.commit()
    rev.citations = None                      # simulate a row from before the migration
    rev.citation_count = None
    db_session.commit()

    _live_citation(db_session, lesson.id, name="added-later")
    lesson_revisions.restore_revision(db_session, lesson.id, rev.id)
    assert [c.source_name for c in _live(db_session, lesson.id)] == ["added-later"]


def test_restoring_a_revision_with_citations_replaces_them(db_session):
    lesson = _lesson(db_session, published=False, slug="restore")
    _live_citation(db_session, lesson.id, name="original")
    rev = lesson_revisions.snapshot_lesson(db_session, lesson.id, reason="regenerate")
    db_session.commit()

    db_session.query(LessonCitation).filter(LessonCitation.lesson_id == lesson.id).delete()
    _live_citation(db_session, lesson.id, name="replacement")

    lesson_revisions.restore_revision(db_session, lesson.id, rev.id)
    assert [c.source_name for c in _live(db_session, lesson.id)] == ["original"]
