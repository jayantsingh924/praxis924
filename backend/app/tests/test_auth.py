import pytest
from app.core.security import create_password_reset_token, verify_password

def test_user_registration(client):
    payload = {
        "email": "testuser@domain.com",
        "password": "strongPassword123!",
        "full_name": "Test User",
        "experience_level": "1-3_years",
        "target_role": "Python Developer"
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    # /register deliberately returns a generic acknowledgement, NOT the created
    # user. Echoing the account back made the response differ between "new" and
    # "already registered", which was an account-enumeration oracle. Asserting on
    # the user object here would pull that back in — check the account exists by
    # signing in instead.
    assert "message" in response.json()

    login = client.post(
        "/api/v1/auth/token",
        json={"email": "testuser@domain.com", "password": "strongPassword123!"},
    )
    assert login.status_code == 200, login.text

def test_user_login(client):
    payload = {
        "email": "testlogin@domain.com",
        "password": "strongPassword123!",
        "full_name": "Test Login",
        "experience_level": "3-5_years",
        "target_role": "Django Developer"
    }
    client.post("/api/v1/auth/register", json=payload)

    login_payload = {
        "email": "testlogin@domain.com",
        "password": "strongPassword123!"
    }
    response = client.post("/api/v1/auth/token", json=login_payload)
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_forgot_password_returns_same_message_for_unknown_email(client):
    resp = client.post("/api/v1/auth/forgot-password", json={"email": "nobody@domain.com"})
    assert resp.status_code == 200
    assert "reset link" in resp.json()["message"].lower()


def test_forgot_password_returns_same_message_for_known_email(client):
    payload = {
        "email": "forgot@domain.com",
        "password": "strongPassword123!",
        "full_name": "Forgot User",
        "experience_level": "fresher",
        "target_role": "Developer",
    }
    client.post("/api/v1/auth/register", json=payload)

    resp = client.post("/api/v1/auth/forgot-password", json={"email": "forgot@domain.com"})
    assert resp.status_code == 200
    assert "reset link" in resp.json()["message"].lower()


def test_reset_password_with_valid_token(client, db_session):
    payload = {
        "email": "reset@domain.com",
        "password": "strongPassword123!",
        "full_name": "Reset User",
        "experience_level": "fresher",
        "target_role": "Developer",
    }
    client.post("/api/v1/auth/register", json=payload)

    from app.domains.identity.models.user import User
    user = db_session.query(User).filter(User.email == "reset@domain.com").first()
    token = create_password_reset_token(user.id, user.email)

    resp = client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "password": "newPassword456!"},
    )
    assert resp.status_code == 200

    login_resp = client.post(
        "/api/v1/auth/token",
        json={"email": "reset@domain.com", "password": "newPassword456!"},
    )
    assert login_resp.status_code == 200

    db_session.refresh(user)
    assert verify_password("newPassword456!", user.password_hash)


def test_reset_password_rejects_invalid_token(client):
    resp = client.post(
        "/api/v1/auth/reset-password",
        json={"token": "not-a-valid-token", "password": "newPassword456!"},
    )
    assert resp.status_code == 422


def test_full_forgot_reset_flow_via_email_token(client, monkeypatch):
    """End-to-end: register → forgot-password → capture emailed token → reset → login."""
    email = "e2e-forgot@domain.com"
    old_pw = "strongPassword123!"
    new_pw = "brandNewPassword789!"

    client.post("/api/v1/auth/register", json={
        "email": email,
        "password": old_pw,
        "full_name": "E2E User",
        "experience_level": "fresher",
        "target_role": "Developer",
    })

    captured: dict = {}

    def _capture_send(to: str, token: str) -> None:
        captured["to"] = to
        captured["token"] = token

    monkeypatch.setattr("app.domains.identity.api.auth.send_password_reset_email", _capture_send)

    forgot = client.post("/api/v1/auth/forgot-password", json={"email": email})
    assert forgot.status_code == 200
    assert captured["to"] == email
    assert captured["token"]

    # Old password must no longer work after reset.
    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": captured["token"], "password": new_pw},
    )
    assert reset.status_code == 200

    old_login = client.post("/api/v1/auth/token", json={"email": email, "password": old_pw})
    assert old_login.status_code == 401

    new_login = client.post("/api/v1/auth/token", json={"email": email, "password": new_pw})
    assert new_login.status_code == 200
    assert "access_token" in new_login.json()
