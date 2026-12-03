"""Self-service change-password (POST /users/me/password) — the profile-page
flow, distinct from /auth/reset-password's mailed-token flow. See
app/api/v1/users.py::change_my_password for the contract this exercises."""
from app.core.security import verify_password


def _register_and_login(client, email: str, password: str) -> str:
    client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Change PW User",
        "experience_level": "fresher",
        "target_role": "Developer",
    })
    login = client.post("/api/v1/auth/token", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    return login.json()["access_token"]


def test_change_password_success_and_old_token_is_revoked(client, db_session):
    email = "changepw@domain.com"
    old_pw = "strongPassword123!"
    new_pw = "brandNewPassword789!"
    token = _register_and_login(client, email, old_pw)
    headers = {"Authorization": f"Bearer {token}"}

    resp = client.post(
        "/api/v1/users/me/password",
        json={"current_password": old_pw, "new_password": new_pw},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text

    # DB actually holds the new hash.
    from app.domains.identity.models.user import User
    user = db_session.query(User).filter(User.email == email).first()
    db_session.refresh(user)
    assert verify_password(new_pw, user.password_hash)
    assert not verify_password(old_pw, user.password_hash)

    # The access token used to authenticate THIS request is now revoked — a
    # password change must not leave the pre-change session usable.
    stale = client.get("/api/v1/users/me", headers=headers)
    assert stale.status_code == 401

    # Old password no longer logs in; new one does.
    old_login = client.post("/api/v1/auth/token", json={"email": email, "password": old_pw})
    assert old_login.status_code == 401
    new_login = client.post("/api/v1/auth/token", json={"email": email, "password": new_pw})
    assert new_login.status_code == 200


def test_change_password_rejects_wrong_current_password(client):
    email = "changepw-wrong@domain.com"
    old_pw = "strongPassword123!"
    token = _register_and_login(client, email, old_pw)
    headers = {"Authorization": f"Bearer {token}"}

    resp = client.post(
        "/api/v1/users/me/password",
        json={"current_password": "totallyWrongPassword1", "new_password": "brandNewPassword789!"},
        headers=headers,
    )
    assert resp.status_code == 401

    # Original password must still work — a rejected change must not mutate anything.
    login = client.post("/api/v1/auth/token", json={"email": email, "password": old_pw})
    assert login.status_code == 200


def test_change_password_rejects_same_password(client):
    email = "changepw-same@domain.com"
    old_pw = "strongPassword123!"
    token = _register_and_login(client, email, old_pw)
    headers = {"Authorization": f"Bearer {token}"}

    resp = client.post(
        "/api/v1/users/me/password",
        json={"current_password": old_pw, "new_password": old_pw},
        headers=headers,
    )
    assert resp.status_code == 422


def test_change_password_rejects_weak_new_password(client):
    email = "changepw-weak@domain.com"
    old_pw = "strongPassword123!"
    token = _register_and_login(client, email, old_pw)
    headers = {"Authorization": f"Bearer {token}"}

    resp = client.post(
        "/api/v1/users/me/password",
        json={"current_password": old_pw, "new_password": "short1"},
        headers=headers,
    )
    assert resp.status_code == 422


def test_change_password_requires_auth(client):
    resp = client.post(
        "/api/v1/users/me/password",
        json={"current_password": "whatever1", "new_password": "brandNewPassword789!"},
    )
    assert resp.status_code in (401, 403)


# ── Live current-password check (POST /users/me/password/verify-current) ──────
# Backs the change-password page's live "is this actually my password?" feedback
# on the Current-password field. See app/api/v1/users.py::verify_current_password.

def test_verify_current_password_correct(client):
    email = "verifypw-correct@domain.com"
    pw = "strongPassword123!"
    token = _register_and_login(client, email, pw)
    headers = {"Authorization": f"Bearer {token}"}

    resp = client.post(
        "/api/v1/users/me/password/verify-current",
        json={"current_password": pw},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json() == {"valid": True}


def test_verify_current_password_wrong(client):
    email = "verifypw-wrong@domain.com"
    pw = "strongPassword123!"
    token = _register_and_login(client, email, pw)
    headers = {"Authorization": f"Bearer {token}"}

    resp = client.post(
        "/api/v1/users/me/password/verify-current",
        json={"current_password": "definitelyNotIt1"},
        headers=headers,
    )
    # A wrong guess is an expected outcome, not an auth failure — 200 with
    # valid=false, never a 401 (that would misread as "your session died").
    assert resp.status_code == 200, resp.text
    assert resp.json() == {"valid": False}


def test_verify_current_password_does_not_mutate_account(client):
    """A wrong guess on the live-check endpoint must be a pure read — it must
    never touch password_hash/token_version, unlike the real change endpoint."""
    email = "verifypw-nomutate@domain.com"
    pw = "strongPassword123!"
    token = _register_and_login(client, email, pw)
    headers = {"Authorization": f"Bearer {token}"}

    client.post(
        "/api/v1/users/me/password/verify-current",
        json={"current_password": "wrongGuess123"},
        headers=headers,
    )

    # The token used above must still be valid, and the real password unchanged.
    me = client.get("/api/v1/users/me", headers=headers)
    assert me.status_code == 200
    login = client.post("/api/v1/auth/token", json={"email": email, "password": pw})
    assert login.status_code == 200


def test_verify_current_password_requires_auth(client):
    resp = client.post(
        "/api/v1/users/me/password/verify-current",
        json={"current_password": "whatever1"},
    )
    assert resp.status_code in (401, 403)
