from app.core.security import get_password_hash
from app.domains.identity.models.user import ExperienceLevel, User


def _make_user(db_session, *, email, full_name):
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


def test_people_search_with_no_query_returns_full_roster(client, db_session):
    viewer = _make_user(db_session, email="viewer-browse@domain.com", full_name="Viewer")
    _make_user(db_session, email="peer1-browse@domain.com", full_name="Peer One")
    _make_user(db_session, email="peer2-browse@domain.com", full_name="Peer Two")

    headers = _login_headers(client, "viewer-browse@domain.com")
    resp = client.get("/api/v1/social/search", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    names = {item["full_name"] for item in body["items"]}
    assert "Peer One" in names
    assert "Peer Two" in names
    # The caller themself must never appear in their own People list.
    assert "Viewer" not in names
    assert body["total"] >= 2


def test_people_search_excludes_inactive_users(client, db_session):
    viewer = _make_user(db_session, email="viewer-inactive@domain.com", full_name="ViewerX")
    inactive = _make_user(db_session, email="inactive-browse@domain.com", full_name="InactivePeer")
    inactive.is_active = False
    db_session.commit()

    headers = _login_headers(client, "viewer-inactive@domain.com")
    resp = client.get("/api/v1/social/search", headers=headers)
    names = {item["full_name"] for item in resp.json()["items"]}
    assert "InactivePeer" not in names


def test_people_search_with_query_still_filters(client, db_session):
    viewer = _make_user(db_session, email="viewer-filter@domain.com", full_name="ViewerY")
    _make_user(db_session, email="findme-browse@domain.com", full_name="Findme Unique")
    _make_user(db_session, email="other-browse@domain.com", full_name="Someone Else")

    headers = _login_headers(client, "viewer-filter@domain.com")
    resp = client.get("/api/v1/social/search", headers=headers, params={"q": "Findme"})
    items = resp.json()["items"]
    assert len(items) == 1
    assert items[0]["full_name"] == "Findme Unique"


def test_people_search_pagination(client, db_session):
    viewer = _make_user(db_session, email="viewer-page@domain.com", full_name="ViewerZ")
    for i in range(5):
        _make_user(db_session, email=f"pagepeer{i}@domain.com", full_name=f"Page Peer {i}")

    headers = _login_headers(client, "viewer-page@domain.com")
    resp = client.get("/api/v1/social/search", headers=headers, params={"skip": 0, "limit": 2})
    body = resp.json()
    assert len(body["items"]) == 2
    assert body["total"] >= 5
