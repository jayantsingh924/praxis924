# Praxis924 — P1: draft-first NULL-vs-[] gap fill (6.3) + per-step structural guard (6.5/6.6).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# test_citations_draft_first.py already covers the NULL (not-recorded) half of 6.3/6.5
# thoroughly (test_restoring_a_pre_g7_revision_does_not_wipe_sources). It never tests the
# OTHER half of the contract — an explicit `[]` payload (a revision that recorded "no
# citations" as a decision) must CLEAR the live list on restore, not leave it alone like NULL
# does. That's the actual gap this file fills for 6.3.

import inspect

from app.domains.curriculum.models.content import LessonCitation
from app.domains.curriculum.services import lesson_revisions
from app.domains.curriculum.services.lesson_revisions import apply_citations


def _lesson(db, *, published=False, slug="p1-draft"):
    from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, GenerationStatus, LessonLevel, LessonSection, SectionType, Technology
    import uuid
    sfx = uuid.uuid4().hex[:8]
    tech = Technology(name="P1DraftT", slug=f"p1-draft-tech-{sfx}")
    db.add(tech)
    db.flush()
    dom = Domain(technology_id=tech.id, name="P1DraftD", slug=f"p1-draft-dom-{sfx}", kind="core")
    db.add(dom)
    db.flush()
    fw = Framework(domain_id=dom.id, name="P1DraftP", slug=f"p1-draft-path-{sfx}", order_index=0)
    db.add(fw)
    db.commit()
    lesson = ContentItem(
        framework_id=fw.id, title="P1 Draft", slug=f"{slug}-{sfx}", topic="t",
        level=LessonLevel.basic, order_index=0, content_format="text",
        status=(ContentStatus.published if published else ContentStatus.draft),
        generation_status=GenerationStatus.generated,
    )
    db.add(lesson)
    db.flush()
    # snapshot_lesson() skips lessons with no authored content ("nothing to lose") — needs at
    # least one section for the snapshot under test to actually produce a revision.
    db.add(LessonSection(lesson_id=lesson.id, section_type=SectionType.main_explanation,
                         order_index=0, content="LIVE PROSE", score=8, rounds=0))
    db.commit()
    db.refresh(lesson)
    return lesson


def _live_citation(db, lesson_id, *, name="src"):
    db.add(LessonCitation(lesson_id=lesson_id, source_name=name, snippet="x", method="fallback"))
    db.commit()


def _live(db, lesson_id):
    return db.query(LessonCitation).filter(LessonCitation.lesson_id == lesson_id).all()


# ── 6.3: the explicit-[] half of the NULL-vs-[] contract ────────────────────────────────────

def test_apply_citations_with_none_is_a_no_op():
    """The half already well-covered elsewhere — repeated here as the direct unit-level
    counterpart, since apply_citations is the actual mechanism both restore paths share."""
    class _FakeQuery:
        def filter(self, *a, **kw):
            raise AssertionError("payload=None must not even query, let alone delete")
    class _FakeDB:
        def query(self, *a, **kw):
            return _FakeQuery()
    assert apply_citations(_FakeDB(), "lesson-id", None) == 0


def test_restoring_a_revision_with_explicit_empty_citations_clears_the_live_list(db_session):
    """THE MISSING HALF: `citations = []` on a revision means "explicitly none" and must CLEAR
    the live list on restore — conflating it with NULL ("not recorded") would mean an old
    snapshot that legitimately had zero citations can never remove citations added since."""
    lesson = _lesson(db_session, published=False, slug="explicit-empty")
    rev = lesson_revisions.snapshot_lesson(db_session, lesson.id, reason="regenerate")
    db_session.commit()
    rev.citations = []          # an explicit decision: this revision has NO sources
    rev.citation_count = 0
    db_session.commit()

    _live_citation(db_session, lesson.id, name="added-after-the-empty-snapshot")
    lesson_revisions.restore_revision(db_session, lesson.id, rev.id)

    assert _live(db_session, lesson.id) == [], (
        "an explicit [] on the restored revision must clear the live citations — "
        "leaving them in place would make [] behave identically to NULL, destroying the "
        "distinction the NOT-NULL-nullable column design exists to preserve"
    )


# ── 6.6: the guard really does check EACH of the four persistence steps ─────────────────────

def test_all_four_persistence_steps_check_lesson_is_published():
    """A count-based guard (`== 2` in the pre-fix version) cannot distinguish "the branch was
    deleted" from "the branch spread to only some steps" — this asserts each of the four call
    sites individually, the same failure mode the original count-based test missed."""
    from app.domains.curriculum.workflows import generation_workflow as gw
    src = inspect.getsource(gw)
    for step_name in (
        "_persist_sections_step", "_persist_exercises_step",
        "_ground_source_step", "_append_citations_step",
    ):
        body = src.split(f"def {step_name}(")[1].split("\n@DBOS.step")[0].split("\ndef ")[0]
        assert "lesson_is_published(" in body, (
            f"{step_name} does not check lesson_is_published() — G7's bug (citations bypassing "
            f"draft-first while sections/exercises honoured it) recurs if any ONE of the four "
            f"steps drifts, which a total-count assertion cannot catch"
        )
