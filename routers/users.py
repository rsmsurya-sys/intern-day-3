"""
Users router: View profile, upload profile picture, and admin user listing.
"""

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from models.user import User
from schemas.user import UserResponse
from services.auth_service import get_current_user, require_admin
from services.user_service import save_profile_picture

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current logged-in user profile",
)
def read_current_user(current_user: User = Depends(get_current_user)):
    """Return profile details for the authenticated user."""
    return current_user


@router.post(
    "/me/profile-picture",
    response_model=UserResponse,
    summary="Upload profile picture for the current user",
)
async def upload_profile_picture(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload an image file (.jpg, .png, .gif, .webp) and save it in uploads/."""
    return await save_profile_picture(db, current_user, file)


@router.get(
    "",
    response_model=list[UserResponse],
    summary="List all users (Admin only)",
)
def list_all_users(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Admin-only endpoint to view all registered users."""
    return list(db.scalars(select(User).order_by(User.id.asc())).all())
