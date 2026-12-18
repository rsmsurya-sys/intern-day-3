"""
Tests for Blog Post CRUD operations, Search, Pagination,
Ownership authorization, and Admin privileges.
"""


def test_create_post_success(client, regular_user, user_headers):
    payload = {
        "title": "Learning SQLAlchemy 2.0",
        "content": "SQLAlchemy 2.0 introduces clean typed mappings and select statements.",
        "published": True,
    }
    response = client.post("/posts", json=payload, headers=user_headers)
    assert response.status_code == 201

    data = response.json()
    assert data["title"] == payload["title"]
    assert data["content"] == payload["content"]
    assert data["author_id"] == regular_user.id
    assert data["author"]["username"] == regular_user.username


def test_create_post_without_auth_fails(client):
    payload = {
        "title": "Unauthorized Post",
        "content": "This post should not be created without authentication.",
    }
    response = client.post("/posts", json=payload)
    assert response.status_code == 401


def test_read_all_posts_with_pagination(client, user_headers):
    # Create 5 posts
    for i in range(1, 6):
        client.post(
            "/posts",
            json={
                "title": f"Blog Post {i}",
                "content": f"Detailed content for blog post number {i}.",
            },
            headers=user_headers,
        )

    # Fetch page 1 with limit 2
    res_page_1 = client.get("/posts?page=1&limit=2")
    assert res_page_1.status_code == 200
    data_1 = res_page_1.json()
    assert data_1["total"] == 5
    assert data_1["page"] == 1
    assert data_1["limit"] == 2
    assert data_1["total_pages"] == 3
    assert len(data_1["items"]) == 2

    # Fetch page 3 (should contain remaining 1 post)
    res_page_3 = client.get("/posts?page=3&limit=2")
    assert res_page_3.status_code == 200
    assert len(res_page_3.json()["items"]) == 1


def test_search_posts_by_keyword(client, user_headers):
    client.post(
        "/posts",
        json={
            "title": "Python Tips and Tricks",
            "content": "Learn list comprehensions and context managers in Python.",
        },
        headers=user_headers,
    )
    client.post(
        "/posts",
        json={
            "title": "Docker Compose Basics",
            "content": "Run multi-container apps easily using Docker Compose.",
        },
        headers=user_headers,
    )

    response = client.get("/posts?search=Docker")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["title"] == "Docker Compose Basics"


def test_read_single_post_success(client, sample_post):
    response = client.get(f"/posts/{sample_post.id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == sample_post.id
    assert data["title"] == sample_post.title


def test_read_single_post_not_found(client):
    response = client.get("/posts/99999")
    assert response.status_code == 404


def test_update_own_post_success(client, sample_post, user_headers):
    response = client.put(
        f"/posts/{sample_post.id}",
        json={"title": "Updated FastAPI Guide"},
        headers=user_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Updated FastAPI Guide"
    assert data["content"] == sample_post.content


def test_update_other_users_post_forbidden(client, sample_post, other_user_headers):
    response = client.put(
        f"/posts/{sample_post.id}",
        json={"title": "Hacked Title"},
        headers=other_user_headers,
    )
    assert response.status_code == 403


def test_admin_can_update_any_post(client, sample_post, admin_headers):
    response = client.put(
        f"/posts/{sample_post.id}",
        json={"title": "Moderated by Admin"},
        headers=admin_headers,
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Moderated by Admin"


def test_delete_own_post_success(client, sample_post, user_headers):
    delete_res = client.delete(f"/posts/{sample_post.id}", headers=user_headers)
    assert delete_res.status_code == 200

    # Confirm post no longer exists
    get_res = client.get(f"/posts/{sample_post.id}")
    assert get_res.status_code == 404


def test_delete_other_users_post_forbidden(client, sample_post, other_user_headers):
    response = client.delete(f"/posts/{sample_post.id}", headers=other_user_headers)
    assert response.status_code == 403


def test_admin_can_delete_any_post(client, sample_post, admin_headers):
    delete_res = client.delete(f"/posts/{sample_post.id}", headers=admin_headers)
    assert delete_res.status_code == 200

    get_res = client.get(f"/posts/{sample_post.id}")
    assert get_res.status_code == 404


def test_create_post_invalid_input_fails(client, user_headers):
    response = client.post(
        "/posts",
        json={
            "title": "Hi",  # Too short (min_length=3)
            "content": "Short",  # Too short (min_length=10)
        },
        headers=user_headers,
    )
    assert response.status_code == 422


def test_update_post_invalid_input_fails(client, sample_post, user_headers):
    response = client.put(
        f"/posts/{sample_post.id}",
        json={"title": "A"},  # Too short (min_length=3)
        headers=user_headers,
    )
    assert response.status_code == 422


def test_list_posts_invalid_pagination_fails(client):
    response = client.get("/posts?page=0&limit=500")
    assert response.status_code == 422


def test_create_post_triggers_background_notification(client, regular_user, user_headers):
    from services.notification_service import recent_notifications

    recent_notifications.clear()
    response = client.post(
        "/posts",
        json={
            "title": "BackgroundTasks in FastAPI",
            "content": "FastAPI BackgroundTasks runs lightweight jobs after returning the response.",
        },
        headers=user_headers,
    )
    assert response.status_code == 201
    assert any(
        "BackgroundTasks in FastAPI" in msg and regular_user.username in msg
        for msg in recent_notifications
    )

