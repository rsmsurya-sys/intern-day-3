"""
Blog Posts router: Full CRUD endpoints with search, pagination, and authorization.
"""

from fastapi import APIRouter, BackgroundTasks, Depends, Path, Query, status
from sqlalchemy.orm import Session

from database import get_db
from models.user import User
from schemas.post import (
    PaginatedPostsResponse,
    PostCreate,
    PostResponse,
    PostUpdate,
)
from services.auth_service import get_current_user, get_optional_current_user
from services.notification_service import send_post_created_notification
from services.post_service import (
    create_post,
    delete_post,
    get_post_by_id,
    get_posts,
    get_user_posts,
    update_post,
)

router = APIRouter(prefix="/posts", tags=["Blog Posts"])


@router.get(
    "",
    response_model=PaginatedPostsResponse,
    summary="View all published blog posts with search & pagination",
)
def list_posts(
    search: str | None = Query(
        default=None, description="Search keyword in post title or content"
    ),
    page: int = Query(default=1, ge=1, description="Page number (starts at 1)"),
    limit: int = Query(
        default=10, ge=1, le=100, description="Number of posts per page"
    ),
    db: Session = Depends(get_db),
):
    """Public endpoint to browse, search, and paginate published blog posts."""
    return get_posts(db, search=search, page=page, limit=limit)


@router.get(
    "/me",
    response_model=PaginatedPostsResponse,
    summary="View current user's own blog posts (including drafts)",
)
def list_my_posts(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return all posts created by the currently logged-in user."""
    return get_user_posts(db, author_id=current_user.id, page=page, limit=limit)


@router.get(
    "/{post_id}",
    response_model=PostResponse,
    summary="View a single blog post by ID",
)
def read_post(
    post_id: int = Path(..., ge=1, description="The ID of the blog post"),
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    """Fetch one blog post by its ID."""
    return get_post_by_id(
        db,
        post_id=post_id,
        current_user_id=current_user.id if current_user else None,
        is_admin=(current_user.role == "admin") if current_user else False,
    )


@router.post(
    "",
    response_model=PostResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new blog post",
)
def create_new_post(
    post_data: PostCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new blog post and trigger a background notification task."""
    post = create_post(db, post_data, author_id=current_user.id)
    background_tasks.add_task(
        send_post_created_notification, post.title, current_user.username
    )
    return post


@router.put(
    "/{post_id}",
    response_model=PostResponse,
    summary="Update a blog post (Owner or Admin)",
)
def update_existing_post(
    post_data: PostUpdate,
    post_id: int = Path(..., ge=1, description="The ID of the blog post to update"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update a blog post. Users can update their own posts; admins can update any."""
    return update_post(db, post_id=post_id, post_data=post_data, current_user=current_user)


@router.delete(
    "/{post_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a blog post (Owner or Admin)",
)
def delete_existing_post(
    post_id: int = Path(..., ge=1, description="The ID of the blog post to delete"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a blog post. Users can delete their own posts; admins can delete any."""
    delete_post(db, post_id=post_id, current_user=current_user)
    return {"message": f"Blog post {post_id} deleted successfully."}
