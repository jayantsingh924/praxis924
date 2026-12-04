def _register_and_login(client, email, full_name="Learner"):
    client.post("/api/v1/auth/register", json={
        "email": email,
        "password": "strongPassword123!",
        "full_name": full_name,
        "experience_level": "fresher",
        "target_role": "Python Developer",
    })
    resp = client.post("/api/v1/auth/token", json={"email": email, "password": "strongPassword123!"})
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_changing_email_updates_it_and_resets_verified_flag(client):
    headers = _register_and_login(client, "before-change@domain.com")

    resp = client.patch(
        "/api/v1/users/me",
        json={"email": "after-change@domain.com", "current_password": "strongPassword123!"},
        headers=headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["email"] == "after-change@domain.com"
    assert body["email_verified"] is False


def test_changing_to_someone_elses_email_is_rejected(client):
    _register_and_login(client, "taken@domain.com")
    headers = _register_and_login(client, "wants-taken@domain.com")

    resp = client.patch(
        "/api/v1/users/me",
        json={"email": "taken@domain.com", "current_password": "strongPassword123!"},
        headers=headers,
    )
    assert resp.status_code >= 400

    # The account's email must be unchanged.
    me = client.get("/api/v1/users/me", headers=headers)
    assert me.json()["email"] == "wants-taken@domain.com"


def test_saving_other_fields_without_email_key_leaves_email_untouched(client):
    headers = _register_and_login(client, "unchanged@domain.com")

    resp = client.patch("/api/v1/users/me", json={"full_name": "New Name"}, headers=headers)
    assert resp.status_code == 200
    assert resp.json()["email"] == "unchanged@domain.com"
    assert resp.json()["full_name"] == "New Name"


def test_setting_email_to_the_same_value_does_not_reset_verified_flag(client, db_session):
    headers = _register_and_login(client, "same-email@domain.com")

    # Fake-verify first so we can prove a same-value "change" doesn't undo it.
    from app.domains.identity.models.user import User
    user = db_session.query(User).filter(User.email == "same-email@domain.com").first()
    user.email_verified = True
    db_session.commit()

    resp = client.patch("/api/v1/users/me", json={"email": "same-email@domain.com"}, headers=headers)
    assert resp.status_code == 200
    assert resp.json()["email_verified"] is True
