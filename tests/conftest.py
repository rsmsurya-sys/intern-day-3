"""
Reusable Pytest fixtures for BlogHub tests.
Provides an isolated SQLite test database, FastAPI TestClient,
pre-created users (regular + admin), auth headers, and sample blog posts.
"""

from pathlib import Path
import sys
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

# Ensure the project root (bloghub/) is on sys.path regardless of where pytest is invoked
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import settings
from database import Base, get_db
from main import app
from models.post import Post
from models.user import User
from services.auth_service import create_access_token, hash_password


@pytest.fixture()
def db_session(tmp_path):
    """
    Create a fresh, isolated SQLite database for each test function.
    All tables are created before the test and dropped afterward.
    """
    test_db_path = tmp_path / "test_bloghub.db"
    test_engine = create_engine(
        f"sqlite:///{test_db_path}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(test_engine, "connect")
    def enable_fk(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autocommit=False,
        autoflush=False,
    )

    Base.metadata.create_all(bind=test_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()


@pytest.fixture()
def client(db_session):
    """
    FastAPI TestClient wired to the isolated test database session.
    Also cleans up any files uploaded during a test.
    """
    existing_uploads = set(settings.UPLOAD_DIR.iterdir()) if settings.UPLOAD_DIR.exists() else set()

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()

    # Remove any test files created in uploads/ during the test
    if settings.UPLOAD_DIR.exists():
        for item in settings.UPLOAD_DIR.iterdir():
            if item not in existing_uploads and item.name != ".gitkeep":
                if item.is_file():
                    item.unlink()


@pytest.fixture()
def regular_user(db_session) -> User:
    """Create and return a standard user ('alice') in the test database."""
    user = User(
        username="alice",
        email="alice@example.com",
        hashed_password=hash_password("password123"),
        role="user",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def other_user(db_session) -> User:
    """Create and return a second standard user ('bob') in the test database."""
    user = User(
        username="bob",
        email="bob@example.com",
        hashed_password=hash_password("password123"),
        role="user",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def admin_user(db_session) -> User:
    """Create and return an admin user ('admin') in the test database."""
    user = User(
        username="admin",
        email="admin@example.com",
        hashed_password=hash_password("adminpass123"),
        role="admin",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def user_headers(regular_user: User) -> dict[str, str]:
    """Authorization header with a valid JWT token for regular_user."""
    token = create_access_token(
        data={
            "sub": str(regular_user.id),
            "username": regular_user.username,
            "role": regular_user.role,
        }
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def other_user_headers(other_user: User) -> dict[str, str]:
    """Authorization header with a valid JWT token for other_user."""
    token = create_access_token(
        data={
            "sub": str(other_user.id),
            "username": other_user.username,
            "role": other_user.role,
        }
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_headers(admin_user: User) -> dict[str, str]:
    """Authorization header with a valid JWT token for admin_user."""
    token = create_access_token(
        data={
            "sub": str(admin_user.id),
            "username": admin_user.username,
            "role": admin_user.role,
        }
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def sample_post(db_session, regular_user: User) -> Post:
    """Create and return a published blog post owned by regular_user."""
    post = Post(
        title="Getting Started with FastAPI",
        content="FastAPI makes building Python REST APIs fast and intuitive.",
        published=True,
        author_id=regular_user.id,
    )
    db_session.add(post)
    db_session.commit()
    db_session.refresh(post)
    return post
