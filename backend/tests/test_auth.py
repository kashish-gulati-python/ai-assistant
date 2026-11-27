from uuid import UUID

from app.core.security import verify_password
from app.models.user import Users


def test_register_user(client, db_session):
    response = client.post(
        "/auth/register",
        json={
            "name": "Kashish Gulati",
            "email": "Kashish@example.com",
            "password": "StrongPassword123",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["email"] == "kashish@example.com"
    assert UUID(data["user_id"])
    assert "created_at" in data

    # Verify user was saved in the test database
    user = db_session.query(Users).filter_by(
        email="kashish@example.com"
    ).first()

    assert user is not None
    assert user.name == "Kashish Gulati"

    # Password must not be stored as plain text
    assert user.password_hash != "StrongPassword123"
    assert verify_password("StrongPassword123", user.password_hash)


def test_register_duplicate_email_returns_409(client):
    payload = {
        "name": "Kashish Gulati",
        "email": "kashish@example.com",
        "password": "StrongPassword123",
    }

    first_response = client.post("/auth/register", json=payload)
    second_response = client.post("/auth/register", json=payload)

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_register_invalid_password_returns_422(client):
    response = client.post(
        "/auth/register",
        json={
            "name": "Kashish Gulati",
            "email": "kashish@example.com",
            "password": "weakpassword",
        },
    )

    assert response.status_code == 422


def test_login_user(client):
    client.post(
        "/auth/register",
        json={
            "name": "Kashish Gulati",
            "email": "kashish@example.com",
            "password": "StrongPassword123",
        },
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "kashish@example.com",
            "password": "StrongPassword123",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["access_token"]
    assert data["token_type"].lower() == "bearer"


def test_login_invalid_password_returns_401(client):
    client.post(
        "/auth/register",
        json={
            "name": "Kashish Gulati",
            "email": "kashish@example.com",
            "password": "StrongPassword123",
        },
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "kashish@example.com",
            "password": "WrongPassword123",
        },
    )

    assert response.status_code == 401


def test_get_me_with_token(client):
    client.post(
        "/auth/register",
        json={
            "name": "Kashish Gulati",
            "email": "kashish@example.com",
            "password": "StrongPassword123",
        },
    )

    login_response = client.post(
        "/auth/login",
        json={
            "email": "kashish@example.com",
            "password": "StrongPassword123",
        },
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["name"] == "Kashish Gulati"
    assert data["email"] == "kashish@example.com"


def test_get_me_without_token_returns_401(client):
    response = client.get("/auth/me")

    assert response.status_code == 401