import pytest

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
    assert response.json()["email"] == "testuser@domain.com"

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
