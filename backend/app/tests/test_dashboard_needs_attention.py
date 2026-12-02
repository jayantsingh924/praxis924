# Praxis924 — GET /api/v1/admin/dashboard/summary: `needs_attention` vs failed RUN counts.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""A failed RUN is not a failed LESSON, and the dashboard must not conflate them.

`generation_queue.failed` is a lifetime count of `generation_runs` rows; it grows every
time an attempt dies and never shrinks when a later attempt rescues the lesson. Rendering
that number as the thing an admin must fix made a healthy platform look broken (30 failed
runs behind lessons that had all since succeeded). `needs_attention` is the actionable
read: LESSONS still sitting at `generation_status = failed`, counted once each however
many attempts they burned.

The later tests cover the rest of the dashboard's derived numbers: `ai_drafts` (the
review queue, narrower than `draft`) and the activity feed's denormalised lesson titles.

Counts are asserted as DELTAS against a baseline taken before inserting, because the
endpoint aggregates over the whole table and the suite shares a database file.
"""
import uuid
from datetime import datetime, timezone

from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, GenerationRun, GenerationRunStatus, GenerationStatus, Technology
from app.domains.identity.models.user import ExperienceLevel, User, UserRole


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _admin_headers(db, client):
    email = f"admin-{_sfx()}@domain.com"
    db.add(User(
        email=email, password_hash=get_password_hash("strongPassword123!"),
        full_name="Admin", experience_level=ExperienceLevel.fresher,
        target_role="Developer", role=UserRole.admin, is_active=True,
    ))
    db.commit()
    resp = client.post("/api/v1/auth/token", json={"email": email, "password": "strongPassword123!"})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _framework(db) -> Framework:
    tech = Technology(name=f"T-{_sfx()}", slug=f"t-{_sfx()}")
    db.add(tech)
    db.commit()
    domain = Domain(technology_id=tech.id, name="Core", slug=f"core-{_sfx()}", kind="core")
    db.add(domain)
    db.commit()
    fw = Framework(domain_id=domain.id, name="B", slug=f"b-{_sfx()}")
    db.add(fw)
    db.commit()
    return fw


def _lesson(db, fw, gen_status: GenerationStatus) -> ContentItem:
    lesson = ContentItem(
        framework_id=fw.id, title=f"Lesson-{_sfx()}", slug=f"l-{_sfx()}",
        status=ContentStatus.draft, generation_status=gen_status,
    )
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson


def _run(db, lesson, status: GenerationRunStatus, attempt: int = 1) -> GenerationRun:
    run = GenerationRun(
        lesson_id=lesson.id, framework_id=lesson.framework_id,
        status=status, attempt=attempt, queued_at=datetime.now(timezone.utc),
    )
    db.add(run)
    db.commit()
    return run


def _queue(client, headers) -> dict:
    resp = client.get("/api/v1/admin/dashboard/summary", headers=headers)
    assert resp.status_code == 200, resp.text
    return resp.json()["generation_queue"]


def test_failed_run_rescued_by_a_later_success_is_not_needs_attention(db_session, client):
    """The regression this field exists for: attempt 1 fails, attempt 2 succeeds. The
    failed RUN row stays forever (it is audit data), but the lesson is fine."""
    headers = _admin_headers(db_session, client)
    before = _queue(client, headers)

    fw = _framework(db_session)
    lesson = _lesson(db_session, fw, GenerationStatus.generated)
    _run(db_session, lesson, GenerationRunStatus.failed, attempt=1)
    _run(db_session, lesson, GenerationRunStatus.generated, attempt=2)

    after = _queue(client, headers)
    assert after["failed"] == before["failed"] + 1        # history still records the miss
    assert after["needs_attention"] == before["needs_attention"]  # …but nothing to act on


def test_lesson_still_failed_counts_as_needs_attention(db_session, client):
    headers = _admin_headers(db_session, client)
    before = _queue(client, headers)

    fw = _framework(db_session)
    lesson = _lesson(db_session, fw, GenerationStatus.failed)
    _run(db_session, lesson, GenerationRunStatus.failed, attempt=1)

    after = _queue(client, headers)
    assert after["needs_attention"] == before["needs_attention"] + 1


def test_needs_attention_counts_the_lesson_once_however_many_attempts_failed(db_session, client):
    """The important one: three dead attempts on ONE lesson is ONE thing to fix, not three.
    Counting runs here is exactly how '30 failures' overstated the damage."""
    headers = _admin_headers(db_session, client)
    before = _queue(client, headers)

    fw = _framework(db_session)
    lesson = _lesson(db_session, fw, GenerationStatus.failed)
    for attempt in (1, 2, 3):
        _run(db_session, lesson, GenerationRunStatus.failed, attempt=attempt)

    after = _queue(client, headers)
    assert after["failed"] == before["failed"] + 3
    assert after["needs_attention"] == before["needs_attention"] + 1


def test_in_flight_runs_are_active_and_never_needs_attention(db_session, client):
    headers = _admin_headers(db_session, client)
    before = _queue(client, headers)

    fw = _framework(db_session)
    queued = _lesson(db_session, fw, GenerationStatus.pending)
    running = _lesson(db_session, fw, GenerationStatus.generating)
    _run(db_session, queued, GenerationRunStatus.queued)
    _run(db_session, running, GenerationRunStatus.generating)

    after = _queue(client, headers)
    assert after["active"] == before["active"] + 2
    assert after["active"] == after["pending"] + after["generating"]
    assert after["needs_attention"] == before["needs_attention"]


def test_completed_only_history_reports_nothing_in_flight(db_session, client):
    """`active` is the ONLY number that answers 'is anything generating right now?' —
    `total`/`completed` are lifetime and stay non-zero forever."""
    headers = _admin_headers(db_session, client)
    fw = _framework(db_session)
    lesson = _lesson(db_session, fw, GenerationStatus.generated)
    _run(db_session, lesson, GenerationRunStatus.generated)

    after = _queue(client, headers)
    assert after["active"] == after["pending"] + after["generating"]
    assert after["total"] >= 1


def test_ai_drafts_counts_only_generated_but_unpublished_lessons(db_session, client):
    """The hero card's middle number is the admin's review queue, so it must exclude
    lessons that were never generated — those are drafts with nothing to review yet."""
    headers = _admin_headers(db_session, client)
    before_counts = client.get("/api/v1/admin/dashboard/summary", headers=headers).json()["content_counts"]

    fw = _framework(db_session)
    _lesson(db_session, fw, GenerationStatus.generated)   # ← the only AI draft
    _lesson(db_session, fw, GenerationStatus.pending)     # never generated: not a draft to review
    published = _lesson(db_session, fw, GenerationStatus.generated)
    published.status = ContentStatus.published            # already shipped: not awaiting publish
    db_session.commit()

    after = client.get("/api/v1/admin/dashboard/summary", headers=headers).json()["content_counts"]
    assert after["ai_drafts"] == before_counts["ai_drafts"] + 1
    assert after["draft"] == before_counts["draft"] + 2    # `draft` is deliberately wider


def test_activity_feed_carries_lesson_titles_not_bare_ids(db_session, client):
    """A feed row that says 'Lesson 3f2a1b8c…' is not something an admin can act on."""
    headers = _admin_headers(db_session, client)
    fw = _framework(db_session)
    lesson = _lesson(db_session, fw, GenerationStatus.generated)
    _run(db_session, lesson, GenerationRunStatus.generated)

    body = client.get("/api/v1/admin/dashboard/summary", headers=headers).json()
    mine = [r for r in body["recent_generation_runs"] if r["lesson_id"] == str(lesson.id)]
    assert mine, "the run just created should be in the recent feed"
    assert mine[0]["lesson_title"] == lesson.title


def test_review_buckets_count_lessons_and_partition_the_catalogue(db_session, client):
    """The same runs-vs-lessons confusion, in the review pipeline.

    These four buckets used to mix denominators — `reviewed`/`pending_review`/
    `failed_review` counted review RUNS while `skipped_review` counted LESSONS — so on real
    data they summed to 404 against 435 lessons (86 open runs spread over 32 lessons). They
    now all count lessons and must partition the catalogue exactly.
    """
    from app.domains.curriculum.models.content import LessonReviewRun

    headers = _admin_headers(db_session, client)
    fw = _framework(db_session)
    lesson = _lesson(db_session, fw, GenerationStatus.generated)
    # THREE open review runs on ONE lesson: one thing for the admin to look at, not three.
    for _ in range(3):
        db_session.add(LessonReviewRun(lesson_id=lesson.id, status="open"))
    db_session.commit()

    body = client.get("/api/v1/admin/dashboard/summary", headers=headers).json()
    q = body["content_quality"]
    assert q["reviewed"] + q["pending_review"] + q["failed_review"] + q["skipped_review"] == q["total_lessons"]
    assert q["total_lessons"] == body["content_counts"]["lessons"]
    assert q["pending_review"] >= 1


def test_a_lesson_with_open_and_resolved_runs_lands_in_one_bucket_only(db_session, client):
    """Precedence: an open finding outranks an already-resolved run on the same lesson,
    otherwise the buckets double-count and stop summing to the catalogue."""
    from app.domains.curriculum.models.content import LessonReviewRun

    headers = _admin_headers(db_session, client)
    before = client.get("/api/v1/admin/dashboard/summary", headers=headers).json()["content_quality"]

    fw = _framework(db_session)
    lesson = _lesson(db_session, fw, GenerationStatus.generated)
    db_session.add(LessonReviewRun(lesson_id=lesson.id, status="acknowledged"))
    db_session.add(LessonReviewRun(lesson_id=lesson.id, status="open"))
    db_session.commit()

    after = client.get("/api/v1/admin/dashboard/summary", headers=headers).json()["content_quality"]
    assert after["pending_review"] == before["pending_review"] + 1
    assert after["reviewed"] == before["reviewed"]          # NOT also counted as reviewed
    assert after["reviewed"] + after["pending_review"] + after["failed_review"] + after["skipped_review"] == after["total_lessons"]
