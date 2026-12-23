from datetime import datetime, timedelta

from app.core.security import get_password_hash
from app.domains.community.models.activity import ONLINE_WINDOW_SECONDS
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.community.models.activity import UserSession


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


def test_admin_user_stats_reports_online_now(client, db_session):
    """online_now must track real presence, not the `active` (account-enabled)
    flag — the whole point of adding it was that `active` equals `total` for any
    install that has never deactivated an account, telling an admin nothing."""
    admin = _make_user(db_session, email="admin3@domain.com", role=UserRole.admin, full_name="Admin Three")
    online_user = _make_user(db_session, email="online3@domain.com", full_name="Online Learner Three")
    offline_user = _make_user(db_session, email="offline3@domain.com", full_name="Offline Learner Three")

    now = datetime.utcnow()
    db_session.add(UserSession(user_id=online_user.id, login_at=now, last_seen_at=now, ended_at=None))
    db_session.commit()

    # Logging in itself opens a UserSession, so the admin is now online too —
    # online_now = admin (just authenticated) + online_user's manual session.
    headers = _login_headers(client, "admin3@domain.com")
    resp = client.get("/api/v1/admin/users/stats", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()

    assert body["total"] == 3  # admin + online_user + offline_user
    assert body["online_now"] == 2
    # active (account-enabled) is unrelated to presence — all three are enabled.
    assert body["active"] == 3
    assert body["online_now"] != body["active"]


def test_admin_delete_user_also_deletes_their_langfuse_traces(client, db_session, monkeypatch):
    from app.integrations.observability import tracing

    deleted = []
    monkeypatch.setattr(tracing, "delete_user_traces", deleted.append)
    _make_user(db_session, email="admin-del@domain.com", role=UserRole.admin, full_name="Admin Del")
    learner = _make_user(db_session, email="gone@domain.com")
    learner_id = learner.id
    resp = client.delete(f"/api/v1/admin/users/{learner_id}", headers=_login_headers(client, "admin-del@domain.com"))
    assert resp.status_code == 204
    assert deleted == [learner_id]
