import pytest

def test_chat_interaction_flow(client):
    # Register and login
    payload = {
        "email": "chatuser@domain.com",
        "password": "strongPassword123!",
        "full_name": "Chat Owner",
        "experience_level": "1-3_years",
        "target_role": "Python Developer"
    }
    client.post("/api/v1/auth/register", json=payload)
    
    login_response = client.post("/api/v1/auth/token", json={
        "email": "chatuser@domain.com",
        "password": "strongPassword123!"
    })
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    # Start chat session
    session_response = client.post(
        "/api/v1/chat/sessions",
        json={"role": "Python Developer"},
        headers=headers
    )
    assert session_response.status_code == 201
    session_id = session_response.json()["id"]
    
    # Send message
    msg_response = client.post(
        f"/api/v1/chat/sessions/{session_id}/message",
        json={"content": "What are Python metaclasses?"},
        headers=headers
    )
    assert msg_response.status_code == 200
    assert msg_response.json()["sender"] == "ai"
    assert "metaclasses" in msg_response.json()["content"] or "Simulated" in msg_response.json()["content"]
