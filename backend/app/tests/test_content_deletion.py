# Praxis924 — tests for content-deletion safety: Tier 1 (in-progress guard) and
# Tier 2 (soft-delete + trash + restore + purge).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from datetime import datetime, timedelta

from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, DataSource, DataSourceStatus, Domain, Framework, GenerationStatus, Technology
from app.domains.community.models.engagement import LessonBookmark, LessonNote
from app.domains.learning.models.progress import LessonProgress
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


def _make_hierarchy(db_session, *, slug="del", generation_status=GenerationStatus.pending, status=ContentStatus.published):
    tech = Technology(name="Python", slug=f"python-{slug}")
    db_session.add(tech)
    db_session.commit()
    domain = Domain(technology_id=tech.id, name="Core", slug="core", kind="core")
    db_session.add(domain)
    db_session.commit()
    fw = Framework(domain_id=domain.id, name="Basics", slug=f"basics-{slug}")
    db_session.add(fw)
    db_session.commit()
    lesson = ContentItem(
        framework_id=fw.id, title="Intro", slug=slug, status=status, generation_status=generation_status,
    )
    db_session.add(lesson)
    db_session.commit()
    db_session.refresh(tech)
    db_session.refresh(fw)
    db_session.refresh(lesson)
    return tech, fw, lesson


# ── Tier 1: in-progress guard ────────────────────────────────────────────────

def test_delete_lesson_blocked_while_generating(client, db_session):
    admin = _make_user(db_session, email="t1a@domain.com", role=UserRole.admin)
    headers = _login_headers(client, "t1a@domain.com")
    _, _, lesson = _make_hierarchy(db_session, slug="gen-lesson", generation_status=GenerationStatus.generating)

    resp = client.delete(f"/api/v1/admin/content/{lesson.id}", headers=headers)
    assert resp.status_code == 422
    assert db_session.query(ContentItem).filter(ContentItem.id == lesson.id).first() is not None


def test_delete_lesson_succeeds_when_not_generating(client, db_session):
    _make_user(db_session, email="t1b@domain.com", role=UserRole.admin)
    headers = _login_headers(client, "t1b@domain.com")
    _, _, lesson = _make_hierarchy(db_session, slug="idle-lesson", generation_status=GenerationStatus.generated)

    resp = client.delete(f"/api/v1/admin/content/{lesson.id}", headers=headers)
    assert resp.status_code == 204


def test_delete_framework_blocked_while_a_lesson_is_generating(client, db_session):
    _make_user(db_session, email="t1c@domain.com", role=UserRole.admin)
    headers = _login_headers(client, "t1c@domain.com")
    _, fw, lesson = _make_hierarchy(db_session, slug="fw-gen", generation_status=GenerationStatus.generating)

    resp = client.delete(f"/api/v1/admin/frameworks/{fw.id}", headers=headers)
    assert resp.status_code == 422
    assert db_session.query(Framework).filter(Framework.id == fw.id).first().deleted_at is None


def test_delete_technology_blocked_while_dataset_indexing(client, db_session):
    _make_user(db_session, email="t1d@domain.com", role=UserRole.admin)
    headers = _login_headers(client, "t1d@domain.com")
    tech, fw, _ = _make_hierarchy(db_session, slug="tech-idx")
    ds = DataSource(framework_id=fw.id, name="ds", status=DataSourceStatus.indexing)
    db_session.add(ds)
    db_session.commit()

    resp = client.delete(f"/api/v1/admin/technologies/{tech.id}", headers=headers)
    assert resp.status_code == 422
    assert db_session.query(Technology).filter(Technology.id == tech.id).first().deleted_at is None


def test_delete_datasource_blocked_while_indexing(client, db_session):
    _make_user(db_session, email="t1e@domain.com", role=UserRole.admin)
    headers = _login_headers(client, "t1e@domain.com")
    _, fw, _ = _make_hierarchy(db_session, slug="ds-idx")
    ds = DataSource(framework_id=fw.id, name="ds", status=DataSourceStatus.indexing)
    db_session.add(ds)
    db_session.commit()

    resp = client.delete(f"/api/v1/admin/datasources/{ds.id}", headers=headers)
    assert resp.status_code == 422


# ── Tier 2: soft-delete, learner visibility, restore, purge, trash ───────────

def test_delete_lesson_soft_deletes_and_hides_from_learner(client, db_session):
    _make_user(db_session, email="t2a@domain.com", role=UserRole.admin)
    admin_headers = _login_headers(client, "t2a@domain.com")
    _make_user(db_session, email="t2a-learner@domain.com")
    learner_headers = _login_headers(client, "t2a-learner@domain.com")
    _, _, lesson = _make_hierarchy(db_session, slug="visible-lesson", generation_status=GenerationStatus.generated)

    visible = client.get(f"/api/v1/content/items/{lesson.id}", headers=learner_headers)
    assert visible.status_code == 200

    delete_resp = client.delete(f"/api/v1/admin/content/{lesson.id}", headers=admin_headers)
    assert delete_resp.status_code == 204

    row = db_session.query(ContentItem).filter(ContentItem.id == lesson.id).first()
    assert row is not None and row.deleted_at is not None

    hidden = client.get(f"/api/v1/content/items/{lesson.id}", headers=learner_headers)
    assert hidden.status_code == 404


def test_delete_technology_soft_deletes_cascade(client, db_session):
    _make_user(db_session, email="t2b@domain.com", role=UserRole.admin)
    headers = _login_headers(client, "t2b@domain.com")
    tech, fw, lesson = _make_hierarchy(db_session, slug="cascade", generation_status=GenerationStatus.generated)

    resp = client.delete(f"/api/v1/admin/technologies/{tech.id}", headers=headers)
    assert resp.status_code == 204

    db_session.refresh(tech)
    db_session.refresh(fw)
    db_session.refresh(lesson)
    assert tech.deleted_at is not None
    assert fw.deleted_at is not None
    assert lesson.deleted_at is not None


def test_restore_technology_restores_cascade_but_not_independent_framework(client, db_session):
    _make_user(db_session, email="t2c@domain.com", role=UserRole.admin)
    headers = _login_headers(client, "t2c@domain.com")
    tech, fw, lesson = _make_hierarchy(db_session, slug="restore", generation_status=GenerationStatus.generated)

    # An independently-trashed second framework under the same technology, deleted earlier.
    core = db_session.query(Domain).filter(Domain.technology_id == tech.id, Domain.slug == "core").first()
    other_fw = Framework(domain_id=core.id, name="Other", slug="other-restore", deleted_at=datetime.utcnow() - timedelta(days=1))
    db_session.add(other_fw)
    db_session.commit()

    client.delete(f"/api/v1/admin/technologies/{tech.id}", headers=headers)

    restore_resp = client.post(f"/api/v1/admin/trash/technology/{tech.id}/restore", headers=headers)
    assert restore_resp.status_code == 200

    db_session.refresh(tech)
    db_session.refresh(fw)
    db_session.refresh(lesson)
    db_session.refresh(other_fw)
    assert tech.deleted_at is None
    assert fw.deleted_at is None
    assert lesson.deleted_at is None
    assert other_fw.deleted_at is not None  # independently-trashed — untouched by restore


def test_learner_data_survives_soft_delete_then_restore(client, db_session):
    admin = _make_user(db_session, email="t2d@domain.com", role=UserRole.admin)
    learner = _make_user(db_session, email="t2d-learner@domain.com")
    headers = _login_headers(client, "t2d@domain.com")
    _, _, lesson = _make_hierarchy(db_session, slug="learner-data", generation_status=GenerationStatus.generated)

    db_session.add(LessonProgress(user_id=learner.id, lesson_id=lesson.id, completed=True, completed_at=datetime.utcnow()))
    db_session.add(LessonNote(user_id=learner.id, content_id=lesson.id, content="my note"))
    db_session.add(LessonBookmark(user_id=learner.id, content_id=lesson.id))
    db_session.commit()

    client.delete(f"/api/v1/admin/content/{lesson.id}", headers=headers)
    client.post(f"/api/v1/admin/trash/content/{lesson.id}/restore", headers=headers)

    assert db_session.query(LessonProgress).filter(LessonProgress.lesson_id == lesson.id).count() == 1
    assert db_session.query(LessonNote).filter(LessonNote.content_id == lesson.id).count() == 1
    assert db_session.query(LessonBookmark).filter(LessonBookmark.content_id == lesson.id).count() == 1


def test_purge_trashed_lesson_permanently_removes_it(client, db_session):
    _make_user(db_session, email="t2e@domain.com", role=UserRole.admin)
    headers = _login_headers(client, "t2e@domain.com")
    _, _, lesson = _make_hierarchy(db_session, slug="purge-me", generation_status=GenerationStatus.generated)

    client.delete(f"/api/v1/admin/content/{lesson.id}", headers=headers)
    purge_resp = client.delete(f"/api/v1/admin/trash/content/{lesson.id}", headers=headers)
    assert purge_resp.status_code == 204
    assert db_session.query(ContentItem).filter(ContentItem.id == lesson.id).first() is None


def test_purge_non_trashed_item_is_rejected(client, db_session):
    _make_user(db_session, email="t2f@domain.com", role=UserRole.admin)
    headers = _login_headers(client, "t2f@domain.com")
    _, _, lesson = _make_hierarchy(db_session, slug="live-lesson", generation_status=GenerationStatus.generated)

    resp = client.delete(f"/api/v1/admin/trash/content/{lesson.id}", headers=headers)
    assert resp.status_code == 404
    assert db_session.query(ContentItem).filter(ContentItem.id == lesson.id).first() is not None


def test_list_trash_and_non_admin_rejected(client, db_session):
    _make_user(db_session, email="t2g@domain.com", role=UserRole.admin)
    _make_user(db_session, email="t2g-learner@domain.com")
    admin_headers = _login_headers(client, "t2g@domain.com")
    learner_headers = _login_headers(client, "t2g-learner@domain.com")
    _, _, lesson = _make_hierarchy(db_session, slug="trash-list", generation_status=GenerationStatus.generated)

    client.delete(f"/api/v1/admin/content/{lesson.id}", headers=admin_headers)

    listing = client.get("/api/v1/admin/trash", headers=admin_headers)
    assert listing.status_code == 200
    kinds_ids = {(row["kind"], row["id"]) for row in listing.json()}
    assert ("content", str(lesson.id)) in kinds_ids

    forbidden = client.get("/api/v1/admin/trash", headers=learner_headers)
    assert forbidden.status_code == 403
