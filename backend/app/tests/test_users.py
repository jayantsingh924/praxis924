import pytest

def test_get_my_profile(client):
    payload = {
        "email": "profile@domain.com",
        "password": "strongPassword123!",
        "full_name": "Profile Owner",
        "experience_level": "1-3_years",
        "target_role": "Python Developer"
    }
    client.post("/api/v1/auth/register", json=payload)
    
    login_response = client.post("/api/v1/auth/token", json={
        "email": "profile@domain.com",
        "password": "strongPassword123!"
    })
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    response = client.get("/api/v1/users/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["full_name"] == "Profile Owner"
