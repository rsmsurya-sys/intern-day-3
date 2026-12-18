"""
Pydantic request and response models for Users and Authentication.
"""

from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    """Schema for registering a new user."""

    username: str = Field(..., min_length=3, max_length=50, examples=["alice"])
    email: EmailStr = Field(..., examples=["alice@example.com"])
    password: str = Field(..., min_length=6, max_length=100, examples=["secret123"])


class UserLogin(BaseModel):
    """Schema for logging in with username (or email) and password."""

    username: str = Field(..., min_length=3, max_length=120, examples=["alice"])
    password: str = Field(..., min_length=1, max_length=100, examples=["secret123"])


class UserSummary(BaseModel):
    """Minimal user info embedded inside a blog post response."""

    id: int
    username: str
    profile_image: str | None = None

    model_config = ConfigDict(from_attributes=True)


class UserResponse(BaseModel):
    """Public user profile returned by API responses (never includes password)."""

    id: int
    username: str
    email: EmailStr
    role: str
    profile_image: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    """JWT access token returned upon successful login."""

    access_token: str
    token_type: str = "bearer"
