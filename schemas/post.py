"""
Pydantic request and response models for Blog Posts.
"""

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

from schemas.user import UserSummary


class PostCreate(BaseModel):
    """Schema for creating a new blog post."""

    title: str = Field(..., min_length=3, max_length=200, examples=["My First Blog Post"])
    content: str = Field(..., min_length=10, examples=["Welcome to BlogHub! Here is my first post."])
    published: bool = Field(default=True)


class PostUpdate(BaseModel):
    """Schema for updating an existing blog post (all fields optional)."""

    title: str | None = Field(default=None, min_length=3, max_length=200)
    content: str | None = Field(default=None, min_length=10)
    published: bool | None = Field(default=None)


class PostResponse(BaseModel):
    """Schema returned for a single blog post."""

    id: int
    title: str
    content: str
    published: bool
    author_id: int
    author: UserSummary
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PaginatedPostsResponse(BaseModel):
    """Schema returned when listing blog posts with pagination metadata."""

    total: int
    page: int
    limit: int
    total_pages: int
    items: list[PostResponse]
