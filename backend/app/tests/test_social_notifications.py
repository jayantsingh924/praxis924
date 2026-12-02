from datetime import datetime, timedelta, timezone

from app.core.security import get_password_hash
from app.tests._factory import core_domain
from app.domains.learning.models.challenge import ChallengeAttempt, LessonChallenge
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Framework, Technology
from app.domains.learning.models.progress import LessonProgress
from app.domains.identity.models.user import ExperienceLevel, User


def _make_user(db_session, *, email, full_name="Learner"):
    user = User(
        email=email,
        password_hash=get_password_hash("strongPassword123!"),
        full_name=full_name,
        experience_level=ExperienceLevel.fresher,
        target_role="Python Developer",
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


def _make_lesson(db_session):
    tech = Technology(name="Python", slug="python-notif-test")
    db_session.add(tech)
    db_session.commit()
    framework = Framework(domain_id=core_domain(db_session, tech).id, name="Basics", slug="basics-notif-test")
    db_session.add(framework)
    db_session.commit()
    lesson = ContentItem(framework_id=framework.id, title="Intro", slug="intro-notif-test")
    db_session.add(lesson)
    db_session.commit()
    db_session.refresh(lesson)
    return lesson


def test_follow_creates_notification_for_followee(client, db_session):
    a = _make_user(db_session, email="follower-a@domain.com", full_name="Alice")
    b = _make_user(db_session, email="followee-b@domain.com", full_name="Bob")

    headers_a = _login_headers(client, "follower-a@domain.com")
    resp = client.post(f"/api/v1/social/{b.id}/follow", headers=headers_a)
    assert resp.status_code == 200

    headers_b = _login_headers(client, "followee-b@domain.com")
    resp = client.get("/api/v1/notifications", headers=headers_b)
    assert resp.status_code == 200
    body = resp.json()
    assert body["unread_count"] == 1
    assert len(body["items"]) == 1
    assert body["items"][0]["type"] == "follow"
    assert body["items"][0]["actor_id"] == str(a.id)
    assert body["items"][0]["read_at"] is None


def test_unfollow_creates_no_notification(client, db_session):
    a = _make_user(db_session, email="follower-c@domain.com", full_name="Carl")
    b = _make_user(db_session, email="followee-d@domain.com", full_name="Dana")

    headers_a = _login_headers(client, "follower-c@domain.com")
    client.post(f"/api/v1/social/{b.id}/follow", headers=headers_a)
    client.delete(f"/api/v1/social/{b.id}/follow", headers=headers_a)

    headers_b = _login_headers(client, "followee-d@domain.com")
    resp = client.get("/api/v1/notifications", headers=headers_b)
    # The follow notification from the initial follow still exists; unfollowing
    # itself must not add a second one.
    assert resp.json()["unread_count"] == 1


def test_mark_all_notifications_read(client, db_session):
    a = _make_user(db_session, email="follower-e@domain.com", full_name="Eve")
    b = _make_user(db_session, email="followee-f@domain.com", full_name="Frank")

    headers_a = _login_headers(client, "follower-e@domain.com")
    client.post(f"/api/v1/social/{b.id}/follow", headers=headers_a)

    headers_b = _login_headers(client, "followee-f@domain.com")
    resp = client.patch("/api/v1/notifications/read-all", headers=headers_b)
    assert resp.status_code == 200

    resp = client.get("/api/v1/notifications", headers=headers_b)
    assert resp.json()["unread_count"] == 0
    assert resp.json()["items"][0]["read_at"] is not None


def test_user_cannot_read_another_users_notification(client, db_session):
    a = _make_user(db_session, email="follower-g@domain.com", full_name="Gina")
    b = _make_user(db_session, email="followee-h@domain.com", full_name="Hank")
    intruder = _make_user(db_session, email="intruder-i@domain.com", full_name="Ivan")

    headers_a = _login_headers(client, "follower-g@domain.com")
    client.post(f"/api/v1/social/{b.id}/follow", headers=headers_a)

    headers_b = _login_headers(client, "followee-h@domain.com")
    notif_id = client.get("/api/v1/notifications", headers=headers_b).json()["items"][0]["id"]

    headers_intruder = _login_headers(client, "intruder-i@domain.com")
    resp = client.patch(f"/api/v1/notifications/{notif_id}/read", headers=headers_intruder)
    assert resp.status_code == 404


def test_feed_reflects_followed_peers_activity(client, db_session):
    viewer = _make_user(db_session, email="viewer-feed@domain.com", full_name="Viewer")
    peer = _make_user(db_session, email="peer-feed@domain.com", full_name="Peer")
    stranger = _make_user(db_session, email="stranger-feed@domain.com", full_name="Stranger")
    lesson = _make_lesson(db_session)

    now = datetime.utcnow()
    db_session.add(LessonProgress(user_id=peer.id, lesson_id=lesson.id, completed=True, completed_at=now))
    db_session.add(LessonProgress(user_id=stranger.id, lesson_id=lesson.id, completed=True, completed_at=now))
    db_session.commit()

    headers_viewer = _login_headers(client, "viewer-feed@domain.com")
    client.post(f"/api/v1/social/{peer.id}/follow", headers=headers_viewer)

    resp = client.get("/api/v1/social/feed", headers=headers_viewer)
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 1
    assert items[0]["kind"] == "lesson_completed"
    assert items[0]["user"]["full_name"] == "Peer"


def test_feed_empty_when_following_no_one(client, db_session):
    viewer = _make_user(db_session, email="lonely-viewer@domain.com", full_name="Lonely")
    headers = _login_headers(client, "lonely-viewer@domain.com")
    resp = client.get("/api/v1/social/feed", headers=headers)
    assert resp.status_code == 200
    assert resp.json() == []


def _make_published_lessons(db_session, count: int, *, suffix: str) -> list[ContentItem]:
    """Leaderboard percentages divide by the count of *published* lessons, so a
    draft fixture would leave lessons_total at 0 and every score at 0%."""
    tech = Technology(name="Python", slug=f"python-{suffix}")
    db_session.add(tech)
    db_session.commit()
    framework = Framework(domain_id=core_domain(db_session, tech).id, name="Basics", slug=f"basics-{suffix}")
    db_session.add(framework)
    db_session.commit()
    lessons = [
        ContentItem(
            framework_id=framework.id, title=f"Lesson {i}", slug=f"lesson-{i}-{suffix}",
            status=ContentStatus.published,
        )
        for i in range(count)
    ]
    db_session.add_all(lessons)
    db_session.commit()
    return lessons


def test_leaderboard_ranks_self_and_followed_peers(client, db_session):
    viewer = _make_user(db_session, email="viewer-board@domain.com", full_name="Viewer")
    peer = _make_user(db_session, email="peer-board@domain.com", full_name="Peer")
    stranger = _make_user(db_session, email="stranger-board@domain.com", full_name="Stranger")
    lessons = _make_published_lessons(db_session, 4, suffix="board")

    now = datetime.now(timezone.utc)
    # Peer out-completes the viewer, so it must outrank them regardless of order.
    for lesson in lessons[:3]:
        db_session.add(LessonProgress(user_id=peer.id, lesson_id=lesson.id, completed=True, completed_at=now))
    db_session.add(LessonProgress(user_id=viewer.id, lesson_id=lessons[0].id, completed=True, completed_at=now))
    # The stranger has the best score but isn't followed — must not appear.
    for lesson in lessons:
        db_session.add(LessonProgress(user_id=stranger.id, lesson_id=lesson.id, completed=True, completed_at=now))
    db_session.commit()

    headers = _login_headers(client, "viewer-board@domain.com")
    client.post(f"/api/v1/social/{peer.id}/follow", headers=headers)

    resp = client.get("/api/v1/social/leaderboard", headers=headers)
    assert resp.status_code == 200
    entries = resp.json()

    assert [e["user"]["full_name"] for e in entries] == ["Peer", "Viewer"]
    # streak_days is deliberately not asserted: this suite runs on SQLite, where
    # func.date() yields a string rather than a date, so the set-membership check
    # in ProgressRepository._streak never matches and every streak reads 0. The
    # same applies to summary(). Streak behaviour is only meaningful on Postgres.
    assert entries[0]["progress"]["lessons_completed"] == 3
    assert entries[0]["progress"]["lessons_total"] == 4
    assert entries[0]["progress"]["completion_pct"] == 75
    assert entries[0]["is_self"] is False
    assert entries[0]["user"]["is_following"] is True
    assert entries[1]["is_self"] is True
    assert entries[1]["progress"]["completion_pct"] == 25


def test_leaderboard_returns_only_self_when_following_no_one(client, db_session):
    viewer = _make_user(db_session, email="solo-board@domain.com", full_name="Solo")
    _make_published_lessons(db_session, 2, suffix="solo-board")

    headers = _login_headers(client, "solo-board@domain.com")
    resp = client.get("/api/v1/social/leaderboard", headers=headers)
    assert resp.status_code == 200
    entries = resp.json()
    assert len(entries) == 1
    assert entries[0]["is_self"] is True
    assert entries[0]["user"]["id"] == str(viewer.id)


def test_leaderboard_route_is_not_shadowed_by_user_id_route(client, db_session):
    """`/{user_id}` has no :uuid converter, so a registration-order regression
    would make this 422 trying to parse "leaderboard" as a UUID."""
    _make_user(db_session, email="shadow-board@domain.com", full_name="Shadow")
    headers = _login_headers(client, "shadow-board@domain.com")
    resp = client.get("/api/v1/social/leaderboard", headers=headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_feed_includes_passed_challenges(client, db_session):
    viewer = _make_user(db_session, email="viewer-challenge@domain.com", full_name="ViewerC")
    peer = _make_user(db_session, email="peer-challenge@domain.com", full_name="PeerC")
    lesson = _make_lesson(db_session)
    challenge = LessonChallenge(lesson_id=lesson.id, title="Two Sum", order_index=0)
    db_session.add(challenge)
    db_session.commit()
    db_session.add(ChallengeAttempt(
        user_id=peer.id, challenge_id=challenge.id, lesson_id=lesson.id,
        code="print(1)", is_submit=True, passed=True,
    ))
    db_session.commit()

    headers = _login_headers(client, "viewer-challenge@domain.com")
    client.post(f"/api/v1/social/{peer.id}/follow", headers=headers)

    resp = client.get("/api/v1/social/feed", headers=headers)
    items = resp.json()
    assert any(i["kind"] == "challenge_passed" and i["user"]["full_name"] == "PeerC" for i in items)
