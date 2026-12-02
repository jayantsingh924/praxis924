# Praxis924 — tests for lesson engagement: notes, like/bookmark, discussions,
# content issue reports.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import time

from app.tests._factory import core_domain

from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Framework, LessonSection, SectionType, Technology
from app.domains.identity.models.user import ExperienceLevel, User, UserRole


def _make_user(db_session, *, email, role=UserRole.user, full_name="Learner"):
    user = User(
        email=email,
        password_hash=get_password_hash("strongPassword123!"),
        full_name=full_name,
        experience_level=ExperienceLevel.fresher,
        target_role="Python Developer",
        role=role,
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def _login_headers(client, email):
    resp = client.post("/api/v1/auth/token", json={"email": email, "password": "strongPassword123!"})
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _make_lesson(db_session, *, slug="engagement-lesson"):
    tech = Technology(name="Python", slug=f"python-{slug}")
    db_session.add(tech)
    db_session.commit()
    fw = Framework(domain_id=core_domain(db_session, tech).id, name="Basics", slug=f"basics-{slug}")
    db_session.add(fw)
    db_session.commit()
    lesson = ContentItem(
        framework_id=fw.id, title="Intro", slug=slug, status=ContentStatus.published,
    )
    db_session.add(lesson)
    db_session.commit()
    section = LessonSection(lesson_id=lesson.id, section_type=SectionType.main_explanation, content="hi")
    db_session.add(section)
    db_session.commit()
    db_session.refresh(lesson)
    db_session.refresh(section)
    return lesson, section


# ── Notes ─────────────────────────────────────────────────────────────────────

def test_create_and_list_note(client, db_session):
    _make_user(db_session, email="notes1@domain.com")
    headers = _login_headers(client, "notes1@domain.com")
    lesson, section = _make_lesson(db_session, slug="notes-lesson")

    resp = client.post(
        f"/api/v1/engagement/lessons/{lesson.id}/notes",
        json={"content": "remember this"}, headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["section_id"] is None

    resp2 = client.post(
        f"/api/v1/engagement/lessons/{lesson.id}/notes",
        json={"content": "section note", "section_id": str(section.id)}, headers=headers,
    )
    assert resp2.status_code == 200
    assert resp2.json()["section_id"] == str(section.id)

    listing = client.get(f"/api/v1/engagement/lessons/{lesson.id}/notes", headers=headers)
    assert len(listing.json()) == 2

    my_notes = client.get("/api/v1/engagement/notes", headers=headers)
    assert len(my_notes.json()) == 2
    assert my_notes.json()[0]["lesson_title"] == "Intro"


def test_note_invalid_section_rejected(client, db_session):
    _make_user(db_session, email="notes2@domain.com")
    headers = _login_headers(client, "notes2@domain.com")
    lesson, _ = _make_lesson(db_session, slug="notes-lesson-2")
    other_lesson, other_section = _make_lesson(db_session, slug="other-lesson")

    resp = client.post(
        f"/api/v1/engagement/lessons/{lesson.id}/notes",
        json={"content": "bad", "section_id": str(other_section.id)}, headers=headers,
    )
    assert resp.status_code == 422


def test_note_edit_delete_authorization(client, db_session):
    _make_user(db_session, email="notes3a@domain.com")
    _make_user(db_session, email="notes3b@domain.com")
    headers_a = _login_headers(client, "notes3a@domain.com")
    headers_b = _login_headers(client, "notes3b@domain.com")
    lesson, _ = _make_lesson(db_session, slug="notes-lesson-3")

    created = client.post(
        f"/api/v1/engagement/lessons/{lesson.id}/notes",
        json={"content": "mine"}, headers=headers_a,
    ).json()
    note_id = created["id"]

    forbidden = client.patch(
        f"/api/v1/engagement/notes/{note_id}", json={"content": "hijack"}, headers=headers_b,
    )
    assert forbidden.status_code == 403

    ok = client.patch(
        f"/api/v1/engagement/notes/{note_id}", json={"content": "edited"}, headers=headers_a,
    )
    assert ok.status_code == 200
    assert ok.json()["content"] == "edited"

    forbidden_delete = client.delete(f"/api/v1/engagement/notes/{note_id}", headers=headers_b)
    assert forbidden_delete.status_code == 403


# ── Like / bookmark ───────────────────────────────────────────────────────────

def test_like_toggle_and_count(client, db_session):
    _make_user(db_session, email="like1@domain.com")
    headers = _login_headers(client, "like1@domain.com")
    lesson, _ = _make_lesson(db_session, slug="like-lesson")

    on = client.post(f"/api/v1/engagement/lessons/{lesson.id}/like", headers=headers).json()
    assert on == {"liked": True, "like_count": 1}

    off = client.post(f"/api/v1/engagement/lessons/{lesson.id}/like", headers=headers).json()
    assert off == {"liked": False, "like_count": 0}


def test_bookmark_toggle_and_saved_list(client, db_session):
    _make_user(db_session, email="bm1@domain.com")
    headers = _login_headers(client, "bm1@domain.com")
    lesson, _ = _make_lesson(db_session, slug="bookmark-lesson")

    resp = client.post(f"/api/v1/engagement/lessons/{lesson.id}/bookmark", headers=headers)
    assert resp.json() == {"bookmarked": True}

    saved = client.get("/api/v1/engagement/lessons/saved", headers=headers)
    assert len(saved.json()) == 1
    assert saved.json()[0]["id"] == str(lesson.id)

    client.post(f"/api/v1/engagement/lessons/{lesson.id}/bookmark", headers=headers)
    saved_after = client.get("/api/v1/engagement/lessons/saved", headers=headers)
    assert saved_after.json() == []


# ── Content issue reports ────────────────────────────────────────────────────

def test_issue_report_create_and_admin_review(client, db_session):
    _make_user(db_session, email="reporter1@domain.com")
    _make_user(db_session, email="reportadmin1@domain.com", role=UserRole.admin)
    learner_headers = _login_headers(client, "reporter1@domain.com")
    admin_headers = _login_headers(client, "reportadmin1@domain.com")
    lesson, section = _make_lesson(db_session, slug="issue-lesson")

    created = client.post(
        f"/api/v1/engagement/lessons/{lesson.id}/report-issue",
        json={"reason": "outdated", "note": "old info", "section_id": str(section.id)},
        headers=learner_headers,
    )
    assert created.status_code == 200
    report_id = created.json()["id"]
    assert created.json()["status"] == "open"

    listed = client.get(f"/api/v1/admin/content/{lesson.id}/issue-reports", headers=admin_headers)
    assert len(listed.json()) == 1

    non_admin = client.get(f"/api/v1/admin/content/{lesson.id}/issue-reports", headers=learner_headers)
    assert non_admin.status_code == 403

    resolved = client.patch(
        f"/api/v1/admin/content/issue-reports/{report_id}", json={"status": "resolved"}, headers=admin_headers,
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"

    listed_open_only = client.get(f"/api/v1/admin/content/{lesson.id}/issue-reports", headers=admin_headers)
    assert listed_open_only.json() == []


def test_issue_report_invalid_section_rejected(client, db_session):
    _make_user(db_session, email="reporter2@domain.com")
    headers = _login_headers(client, "reporter2@domain.com")
    lesson, _ = _make_lesson(db_session, slug="issue-lesson-2")
    _, other_section = _make_lesson(db_session, slug="issue-lesson-other")

    resp = client.post(
        f"/api/v1/engagement/lessons/{lesson.id}/report-issue",
        json={"reason": "incorrect", "section_id": str(other_section.id)},
        headers=headers,
    )
    assert resp.status_code == 422


# ── Discussions ───────────────────────────────────────────────────────────────

def test_discussion_post_reply_and_reply_to_reply_rejected(client, db_session):
    _make_user(db_session, email="disc1@domain.com")
    headers = _login_headers(client, "disc1@domain.com")
    lesson, _ = _make_lesson(db_session, slug="disc-lesson")

    top = client.post(
        f"/api/v1/engagement/lessons/{lesson.id}/comments", json={"content": "question?"}, headers=headers,
    )
    assert top.status_code == 200
    top_id = top.json()["id"]

    time.sleep(2.1)  # clear the per-user comment rate-limit window
    reply = client.post(
        f"/api/v1/engagement/lessons/{lesson.id}/comments",
        json={"content": "answer", "parent_id": top_id}, headers=headers,
    )
    assert reply.status_code == 200
    reply_id = reply.json()["id"]

    time.sleep(2.1)
    nested = client.post(
        f"/api/v1/engagement/lessons/{lesson.id}/comments",
        json={"content": "nested", "parent_id": reply_id}, headers=headers,
    )
    assert nested.status_code == 422

    listing = client.get(f"/api/v1/engagement/lessons/{lesson.id}/comments", headers=headers)
    assert len(listing.json()) == 1
    assert len(listing.json()[0]["replies"]) == 1


def test_discussion_report_idempotent_and_admin_hide(client, db_session):
    _make_user(db_session, email="disc2@domain.com")
    _make_user(db_session, email="discadmin@domain.com", role=UserRole.admin)
    headers = _login_headers(client, "disc2@domain.com")
    admin_headers = _login_headers(client, "discadmin@domain.com")
    lesson, _ = _make_lesson(db_session, slug="disc-lesson-2")

    top = client.post(
        f"/api/v1/engagement/lessons/{lesson.id}/comments", json={"content": "spam"}, headers=headers,
    ).json()

    r1 = client.post(f"/api/v1/engagement/comments/{top['id']}/report", json={"reason": "spam"}, headers=headers)
    r2 = client.post(f"/api/v1/engagement/comments/{top['id']}/report", json={"reason": "spam"}, headers=headers)
    assert r1.status_code == 200 and r2.status_code == 200

    queue = client.get("/api/v1/admin/discussions/reports", headers=admin_headers)
    assert len(queue.json()) == 1
    assert queue.json()[0]["report_count"] == 1

    non_admin_queue = client.get("/api/v1/admin/discussions/reports", headers=headers)
    assert non_admin_queue.status_code == 403

    hidden = client.post(f"/api/v1/admin/discussions/comments/{top['id']}/hide", headers=admin_headers)
    assert hidden.status_code == 200

    listing_after_hide = client.get(f"/api/v1/engagement/lessons/{lesson.id}/comments", headers=headers)
    assert listing_after_hide.json() == []
