"""
Blog Post CRUD service with search, pagination, and role/ownership checks.
"""

import math
from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from models.post import Post
from models.user import User
from schemas.post import PaginatedPostsResponse, PostCreate, PostResponse, PostUpdate


def create_post(db: Session, post_data: PostCreate, author_id: int) -> Post:
    """Create a new blog post in the database for the given author."""
    new_post = Post(
        title=post_data.title,
        content=post_data.content,
        published=post_data.published,
        author_id=author_id,
    )
    db.add(new_post)
    db.commit()
    db.refresh(new_post)

    # Reload with author relationship so PostResponse serializes cleanly
    return get_post_by_id(db, new_post.id, current_user_id=author_id, is_admin=False)


def get_posts(
    db: Session,
    search: str | None = None,
    page: int = 1,
    limit: int = 10,
) -> PaginatedPostsResponse:
    """
    Retrieve published blog posts with optional keyword search and pagination.
    """
    filters = [Post.published.is_(True)]

    if search:
        keyword = f"%{search.strip()}%"
        filters.append(or_(Post.title.ilike(keyword), Post.content.ilike(keyword)))

    # Count total matching posts for pagination metadata
    total = db.scalar(select(func.count(Post.id)).where(*filters)) or 0
    total_pages = math.ceil(total / limit) if total > 0 else 1

    # Fetch the requested page ordered newest-first
    offset = (page - 1) * limit
    statement = (
        select(Post)
        .options(joinedload(Post.author))
        .where(*filters)
        .order_by(Post.created_at.desc(), Post.id.desc())
        .offset(offset)
        .limit(limit)
    )
    posts = list(db.scalars(statement).all())

    return PaginatedPostsResponse(
        total=total,
        page=page,
        limit=limit,
        total_pages=total_pages,
        items=[PostResponse.model_validate(post) for post in posts],
    )


def get_user_posts(
    db: Session,
    author_id: int,
    page: int = 1,
    limit: int = 10,
) -> PaginatedPostsResponse:
    """Retrieve all posts (including drafts) belonging to a specific user."""
    total = db.scalar(select(func.count(Post.id)).where(Post.author_id == author_id)) or 0
    total_pages = math.ceil(total / limit) if total > 0 else 1

    offset = (page - 1) * limit
    statement = (
        select(Post)
        .options(joinedload(Post.author))
        .where(Post.author_id == author_id)
        .order_by(Post.created_at.desc(), Post.id.desc())
        .offset(offset)
        .limit(limit)
    )
    posts = list(db.scalars(statement).all())

    return PaginatedPostsResponse(
        total=total,
        page=page,
        limit=limit,
        total_pages=total_pages,
        items=[PostResponse.model_validate(post) for post in posts],
    )


def get_post_by_id(
    db: Session,
    post_id: int,
    current_user_id: int | None = None,
    is_admin: bool = False,
) -> Post:
    """Fetch a single blog post by ID, hiding unpublished drafts from other users."""
    post = db.scalar(
        select(Post).options(joinedload(Post.author)).where(Post.id == post_id)
    )
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Blog post with id {post_id} was not found.",
        )

    # Draft posts can only be viewed by their author or an admin
    if not post.published and post.author_id != current_user_id and not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this unpublished post.",
        )

    return post


def _verify_manage_permission(post: Post, current_user: User) -> None:
    """Ensure only the post's author or an admin can modify or delete a post."""
    if post.author_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only manage your own blog posts.",
        )


def update_post(
    db: Session,
    post_id: int,
    post_data: PostUpdate,
    current_user: User,
) -> Post:
    """Update an existing blog post if the user is the owner or an admin."""
    post = db.scalar(
        select(Post).options(joinedload(Post.author)).where(Post.id == post_id)
    )
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Blog post with id {post_id} was not found.",
        )

    _verify_manage_permission(post, current_user)

    # Update only the fields provided in the request body
    updates = post_data.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(post, field, value)

    db.commit()
    db.refresh(post)
    return post


def delete_post(db: Session, post_id: int, current_user: User) -> None:
    """Delete a blog post if the user is the owner or an admin."""
    post = db.scalar(select(Post).where(Post.id == post_id))
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Blog post with id {post_id} was not found.",
        )

    _verify_manage_permission(post, current_user)

    db.delete(post)
    db.commit()
