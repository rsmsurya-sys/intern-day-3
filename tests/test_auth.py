"""
Tests for Health check, User Registration, Login, Authentication errors,
Role checks, and Profile Picture Uploads.
"""


def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}
    assert "x-process-time" in response.headers


def test_register_user_success(client):
    payload = {
        "username": "charlie",
        "email": "charlie@example.com",
        "password": "mypassword123",
    }
    response = client.post("/auth/register", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert data["username"] == "charlie"
    assert data["email"] == "charlie@example.com"
    assert data["role"] == "user"
    assert "hashed_password" not in data
    assert "password" not in data


def test_register_duplicate_username_fails(client, regular_user):
    payload = {
        "username": regular_user.username,
        "email": "different@example.com",
        "password": "password123",
    }
    response = client.post("/auth/register", json=payload)
    assert response.status_code == 400
    assert "username" in response.json()["detail"].lower()


def test_register_duplicate_email_fails(client, regular_user):
    payload = {
        "username": "newname",
        "email": regular_user.email,
        "password": "password123",
    }
    response = client.post("/auth/register", json=payload)
    assert response.status_code == 400
    assert "email" in response.json()["detail"].lower()


def test_register_invalid_data_fails(client):
    payload = {
        "username": "ab",  # Too short (min_length=3)
        "email": "not-an-email",
        "password": "123",  # Too short (min_length=6)
    }
    response = client.post("/auth/register", json=payload)
    assert response.status_code == 422


def test_login_success_with_username(client, regular_user):
    response = client.post(
        "/auth/login",
        json={"username": regular_user.username, "password": "password123"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_success_with_email(client, regular_user):
    response = client.post(
        "/auth/login",
        json={"username": regular_user.email, "password": "password123"},
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_wrong_password_returns_401(client, regular_user):
    response = client.post(
        "/auth/login",
        json={"username": regular_user.username, "password": "wrongpassword"},
    )
    assert response.status_code == 401


def test_login_nonexistent_user_returns_401(client):
    response = client.post(
        "/auth/login",
        json={"username": "nobody", "password": "password123"},
    )
    assert response.status_code == 401


def test_get_current_user_authenticated(client, regular_user, user_headers):
    response = client.get("/users/me", headers=user_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == regular_user.username
    assert data["email"] == regular_user.email


def test_auth_error_missing_token(client):
    response = client.get("/users/me")
    assert response.status_code == 401


def test_auth_error_invalid_token(client):
    response = client.get(
        "/users/me",
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )
    assert response.status_code == 401


def test_admin_endpoint_forbidden_for_regular_user(client, user_headers):
    response = client.get("/users", headers=user_headers)
    assert response.status_code == 403


def test_admin_endpoint_allowed_for_admin(client, regular_user, admin_user, admin_headers):
    response = client.get("/users", headers=admin_headers)
    assert response.status_code == 200
    usernames = [u["username"] for u in response.json()]
    assert "alice" in usernames
    assert "admin" in usernames


def test_upload_profile_picture_and_serve_static(client, user_headers):
    # Minimal valid PNG header bytes for testing file upload
    fake_png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"

    upload_response = client.post(
        "/users/me/profile-picture",
        headers=user_headers,
        files={"file": ("avatar.png", fake_png_bytes, "image/png")},
    )
    assert upload_response.status_code == 200
    image_url = upload_response.json()["profile_image"]
    assert image_url is not None
    assert image_url.startswith("/uploads/")

    # Verify the uploaded file is served via StaticFiles
    static_response = client.get(image_url)
    assert static_response.status_code == 200
    assert static_response.content == fake_png_bytes


def test_upload_non_image_file_rejected(client, user_headers):
    response = client.post(
        "/users/me/profile-picture",
        headers=user_headers,
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert response.status_code == 400


def test_register_triggers_background_welcome_notification(client):
    from services.notification_service import recent_notifications

    recent_notifications.clear()
    response = client.post(
        "/auth/register",
        json={
            "username": "notify_user",
            "email": "notify@example.com",
            "password": "password123",
        },
    )
    assert response.status_code == 201
    assert any(
        "Welcome notification sent to notify_user (notify@example.com)" in msg
        for msg in recent_notifications
    )
