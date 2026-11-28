
import uuid

def test_register_user(client):
    email = f"user-{uuid.uuid4().hex}@example.com"
    password = "StrongPassword123!"

    response = client.post(
        "/v1/auth/register",
        json={
            "email": email,
            "password": password
        }
    )

    assert response.status_code == 201
    assert response.json()["email"] == email
    assert response.json()["role"] == "user"
    assert "password" not in response.json()
    assert "password_hash" not in response.json()


def test_register_duplicate_email(client):
    email = f"duplicate-{uuid.uuid4().hex}@example.com"
    password = "StrongPassword123!"

    # First registration
    first_response = client.post(
        "/v1/auth/register",
        json={
            "email": email,
            "password": password
        }
    )

    assert first_response.status_code == 201

    # Second registration with the same email
    second_response = client.post(
        "/v1/auth/register",
        json={
            "email": email,
            "password": password
        }
    )

    assert second_response.status_code == 409
    assert second_response.json()["detail"] == "Email already registered"


def test_login_success(client):
    email = f"login-{uuid.uuid4().hex}@example.com"
    password = "StrongPassword123!"

    # First, register the user
    client.post(
        "/v1/auth/register",
        json={
            "email": email,
            "password": password
        }
    )

    # Then, log in using the same credentials
    response = client.post(
        "/v1/auth/login",
        data={
            "username": email,
            "password": password
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_wrong_password(client):
    email = f"wrong-{uuid.uuid4().hex}@example.com"
    password = "StrongPassword123!"

    # Register the user
    client.post(
        "/v1/auth/register",
        json={
            "email": email,
            "password": password
        }
    )

    # Attempt login with an incorrect password
    response = client.post(
        "/v1/auth/login",
        data={
            "username": email,
            "password": "WrongPassword123!"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


def test_get_current_user(client):
    email = f"profile-{uuid.uuid4().hex}@example.com"
    password = "StrongPassword123!"

    # Register user
    client.post(
        "/v1/auth/register",
        json={
            "email": email,
            "password": password
        }
    )

    # Login and obtain JWT
    login_response = client.post(
        "/v1/auth/login",
        data={
            "username": email,
            "password": password
        }
    )

    token = login_response.json()["access_token"]

    # Access protected profile endpoint
    response = client.get(
        "/v1/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    assert response.json()["email"] == email
    assert response.json()["role"] == "user"


def test_get_current_user_without_token(client):
    response = client.get("/v1/auth/me")

    assert response.status_code == 401


def test_get_current_user_with_invalid_token(client):
    response = client.get(
        "/v1/auth/me",
        headers={
            "Authorization": "Bearer invalid.token.value"
        }
    )

    assert response.status_code == 401

