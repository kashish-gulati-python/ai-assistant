from uuid import uuid4

from app.models.conversations import Conversations


def register_and_login(client, email="kashish@example.com"):
    client.post(
        "/auth/register",
        json={
            "name": "Kashish Gulati",
            "email": email,
            "password": "StrongPassword123",
        },
    )

    response = client.post(
        "/auth/login",
        json={
            "email": email,
            "password": "StrongPassword123",
        },
    )

    assert response.status_code == 200

    return response.json()["access_token"]


def test_create_conversation(client, db_session):
    token = register_and_login(client)

    response = client.post(
        "/conversations/",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "My first conversation"},
    )

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "My first conversation"
    assert data["conversation_id"]
    assert data["created_at"]

    # Verify it was persisted in the database
    conversation = db_session.query(Conversations).filter_by(
        title="My first conversation"
    ).first()

    assert conversation is not None
    assert conversation.title == "My first conversation"


def test_list_conversations(client):
    token = register_and_login(client)

    client.post(
        "/conversations/",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "First conversation"},
    )

    client.post(
        "/conversations/",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "Second conversation"},
    )

    response = client.get(
        "/conversations/",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 2
    assert {item["title"] for item in data} == {
        "First conversation",
        "Second conversation",
    }


def test_send_message(client):
    token = register_and_login(client)

    conversation_response = client.post(
        "/conversations/",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "Chat test"},
    )

    conversation_id = conversation_response.json()["conversation_id"]

    response = client.post(
        f"/conversations/{conversation_id}/messages/",
        headers={"Authorization": f"Bearer {token}"},
        json={"content": "Hello assistant"},
    )

    assert response.status_code == 201

    data = response.json()

    assert data["generation_status"] == "completed"
    assert data["user_message"]["content"] == "Hello assistant"
    assert data["user_message"]["role"] == "user"

    assert data["assistant_message"]["content"] == "Echo: Hello assistant"
    assert data["assistant_message"]["role"] == "assistant"
    assert data["error"] is None


def test_get_messages(client):
    token = register_and_login(client)

    conversation_response = client.post(
        "/conversations/",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "Messages test"},
    )

    conversation_id = conversation_response.json()["conversation_id"]

    client.post(
        f"/conversations/{conversation_id}/messages/",
        headers={"Authorization": f"Bearer {token}"},
        json={"content": "First message"},
    )

    response = client.get(
        f"/conversations/{conversation_id}/messages/",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 2
    assert data[0]["content"] == "First message"
    assert data[0]["role"] == "user"
    assert data[1]["content"] == "Echo: First message"
    assert data[1]["role"] == "assistant"


def test_send_message_to_nonexistent_conversation_returns_404(client):
    token = register_and_login(client)

    response = client.post(
        f"/conversations/{uuid4()}/messages/",
        headers={"Authorization": f"Bearer {token}"},
        json={"content": "Hello"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Conversation not found"


def test_conversation_endpoint_requires_authentication(client):
    response = client.get("/conversations/")

    assert response.status_code == 401

def test_get_conversation_details(client):
    token = register_and_login(client)

    create_response = client.post(
        "/conversations/",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "Details test"},
    )

    conversation_id = create_response.json()["conversation_id"]

    response = client.get(
        f"/conversations/{conversation_id}/",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Details test"
    assert response.json()["conversation_id"] == conversation_id


def test_user_cannot_access_another_users_conversation(client):
    token1 = register_and_login(client, email="user1@example.com")

    create_response = client.post(
        "/conversations/",
        headers={"Authorization": f"Bearer {token1}"},
        json={"title": "Private conversation"},
    )

    conversation_id = create_response.json()["conversation_id"]

    token2 = register_and_login(client, email="user2@example.com")

    response = client.get(
        f"/conversations/{conversation_id}/",
        headers={"Authorization": f"Bearer {token2}"},
    )

    assert response.status_code == 404


def test_delete_conversation(client):
    token = register_and_login(client)

    create_response = client.post(
        "/conversations/",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "Delete me"},
    )

    conversation_id = create_response.json()["conversation_id"]

    response = client.delete(
        f"/conversations/{conversation_id}/",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["deleted"] is True
    assert response.json()["id"] == conversation_id

    # Soft-deleted conversation should no longer be accessible
    details_response = client.get(
        f"/conversations/{conversation_id}/",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert details_response.status_code == 404


def test_deleted_conversation_not_in_list(client):
    token = register_and_login(client)

    create_response = client.post(
        "/conversations/",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "Deleted conversation"},
    )

    conversation_id = create_response.json()["conversation_id"]

    client.delete(
        f"/conversations/{conversation_id}/",
        headers={"Authorization": f"Bearer {token}"},
    )

    response = client.get(
        "/conversations/",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert all(
        item["conversation_id"] != conversation_id
        for item in response.json()
    )