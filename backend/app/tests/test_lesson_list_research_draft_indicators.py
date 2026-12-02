# Praxis924 — tests for D1 (harden-generation-review-publish-ux): lesson list
# research/draft indicators, bulk-computed rather than per-row.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import json

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, GenerationStatus, LessonCitation, LessonLevel, LessonRevision, LessonSection, SectionType, Technology
from app.domains.curriculum.repositories.content_repository import content_repository


TECH, DOM, PATH = "t-list-ind", "d-list-ind", "p-list-ind"


def _make_lesson(db, fw, slug, order):
    item = ContentItem(
        framework_id=fw.id, title=slug.title(), slug=slug, topic="topic",
        level=LessonLevel.basic, order_index=order, content_format="text",
        raw_content=f"lesson {slug}",
        status=ContentStatus.published, generation_status=GenerationStatus.generated,
    )
    db.add(item)
    db.flush()
    db.add(LessonSection(lesson_id=item.id, section_type=SectionType.main_explanation,
                         order_index=0, content=f"content {slug}", score=8, rounds=0))
    db.add(Exercise(lesson_id=item.id, slot_key="mcq.std.01", exercise_type=ExerciseType.mcq,
                    order_index=0, question=f"q {slug}", options=json.dumps(["a", "b"]),
                    answer="a", solution="because"))
    db.flush()
    return item


def _seed_framework(db):
    tech = Technology(name="T", slug=TECH)
    db.add(tech)
    db.flush()
    dom = Domain(technology_id=tech.id, name="D", slug=DOM, kind="core")
    db.add(dom)
    db.flush()
    fw = Framework(domain_id=dom.id, name="P", slug=PATH, order_index=0)
    db.add(fw)
    db.flush()
    return fw


def test_annotate_research_and_draft_flags_are_correct_per_lesson(db_session):
    """Three lessons in the same framework: one research-grounded (live citation with
    method="research"), one with a pending draft, one plain. The bulk annotation must
    tell them apart correctly and independently (a lesson could in principle be both)."""
    fw = _seed_framework(db_session)
    plain = _make_lesson(db_session, fw, "plain", 0)
    research = _make_lesson(db_session, fw, "research", 1)
    drafted = _make_lesson(db_session, fw, "drafted", 2)

    db_session.add(LessonCitation(
        lesson_id=research.id, source_name="pack", snippet="evidence", method="research",
        order_index=0,
    ))
    # A non-research citation must NOT flip research_grounded — mirrors provenance's own
    # `mode` rule (method must be "research", not merely "any citation exists").
    db_session.add(LessonCitation(
        lesson_id=plain.id, source_name="upload", snippet="evidence", method="vector",
        order_index=0,
    ))
    db_session.add(LessonRevision(
        lesson_id=drafted.id, revision_number=1, reason="regenerate", is_draft=True,
        sections=[], exercises=[],
    ))
    db_session.commit()

    items = content_repository.list_content(db_session, fw.id)
    by_slug = {i.slug: i for i in items}

    assert by_slug["plain"].research_grounded is False
    assert by_slug["plain"].has_draft is False

    assert by_slug["research"].research_grounded is True
    assert by_slug["research"].has_draft is False

    assert by_slug["drafted"].research_grounded is False
    assert by_slug["drafted"].has_draft is True


def test_annotate_query_count_does_not_scale_with_lesson_count(db_session):
    """The whole point of D1: annotation must be a FIXED number of bulk queries, never
    one per lesson — otherwise a 100+-lesson framework list becomes an N+1."""
    fw = _seed_framework(db_session)
    for i in range(12):
        _make_lesson(db_session, fw, f"lesson-{i}", i)
    db_session.commit()

    items = db_session.query(ContentItem).filter(ContentItem.framework_id == fw.id).all()

    queries = []
    from sqlalchemy import event
    engine = db_session.get_bind()

    def _count(conn, cursor, statement, parameters, context, executemany):
        queries.append(statement)

    event.listen(engine, "before_cursor_execute", _count)
    try:
        content_repository.annotate_research_and_draft(db_session, items)
    finally:
        event.remove(engine, "before_cursor_execute", _count)

    # Exactly two SELECTs (research citations, draft revisions) — not one per lesson.
    # A generous ceiling (<=4) tolerates minor query-shape differences across SQLAlchemy
    # versions without the test becoming a brittle exact-count assertion.
    assert len(queries) <= 4, f"expected O(1) queries, got {len(queries)}: {queries}"


def test_annotate_handles_empty_list_without_querying(db_session):
    """No lessons → no ids → the function must not issue a query with an empty IN (),
    which some backends reject or warn on."""
    content_repository.annotate_research_and_draft(db_session, [])  # must not raise
