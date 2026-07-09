from datetime import datetime, timedelta

from app.core.security import get_password_hash
from app.models.activity import ONLINE_WINDOW_SECONDS
from app.models.user import ExperienceLevel, User, UserRole
from app.models.activity import UserSession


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


def test_admin_user_list_reports_online_status(client, db_session):
    admin = _make_user(db_session, email="admin1@domain.com", role=UserRole.admin, full_name="Admin One")
    online_user = _make_user(db_session, email="online1@domain.com", full_name="Online Learner")
    offline_user = _make_user(db_session, email="offline1@domain.com", full_name="Offline Learner")
    no_session_user = _make_user(db_session, email="nosession1@domain.com", full_name="No Session Learner")

    now = datetime.utcnow()
    db_session.add(UserSession(
        user_id=online_user.id, login_at=now, last_seen_at=now, ended_at=None,
    ))
    db_session.add(UserSession(
        user_id=offline_user.id,
        login_at=now - timedelta(seconds=ONLINE_WINDOW_SECONDS + 600),
        last_seen_at=now - timedelta(seconds=ONLINE_WINDOW_SECONDS + 300),
        ended_at=None,
    ))
    db_session.commit()

    headers = _login_headers(client, "admin1@domain.com")
    resp = client.get("/api/v1/admin/users", headers=headers)
    assert resp.status_code == 200
    by_email = {item["email"]: item for item in resp.json()["items"]}

    assert by_email["online1@domain.com"]["is_online"] is True
    assert by_email["offline1@domain.com"]["is_online"] is False
    assert by_email["nosession1@domain.com"]["is_online"] is False


def test_admin_user_list_filters_by_is_online(client, db_session):
    admin = _make_user(db_session, email="admin2@domain.com", role=UserRole.admin, full_name="Admin Two")
    online_user = _make_user(db_session, email="online2@domain.com", full_name="Online Learner Two")
    offline_user = _make_user(db_session, email="offline2@domain.com", full_name="Offline Learner Two")

    now = datetime.utcnow()
    db_session.add(UserSession(user_id=online_user.id, login_at=now, last_seen_at=now, ended_at=None))
    db_session.commit()

    headers = _login_headers(client, "admin2@domain.com")

    resp = client.get("/api/v1/admin/users", headers=headers, params={"is_online": "true"})
    emails = {item["email"] for item in resp.json()["items"]}
    assert "online2@domain.com" in emails
    assert "offline2@domain.com" not in emails

    resp = client.get("/api/v1/admin/users", headers=headers, params={"is_online": "false"})
    emails = {item["email"] for item in resp.json()["items"]}
    assert "offline2@domain.com" in emails
    assert "online2@domain.com" not in emails
