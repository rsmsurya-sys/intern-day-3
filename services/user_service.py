"""
User service for registration, login verification, and profile picture uploads.
"""

import uuid
from pathlib import Path
from fastapi import HTTPException, UploadFile, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from config import settings
from models.user import User
from schemas.user import UserCreate, UserLogin
from services.auth_service import hash_password, verify_password

# Allowed image file extensions and maximum upload size (5 MB)
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
MAX_UPLOAD_SIZE_BYTES = 5 * 1024 * 1024


def register_user(db: Session, user_data: UserCreate) -> User:
    """Create a new user in the database after checking for duplicates."""
    existing_user = db.scalar(
        select(User).where(
            or_(User.username == user_data.username, User.email == user_data.email)
        )
    )
    if existing_user:
        if existing_user.username == user_data.username:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username is already taken.",
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already registered.",
        )

    new_user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        role="user",  # New registrations always start with the standard 'user' role
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


def authenticate_user(db: Session, login_data: UserLogin) -> User:
    """Verify user credentials by username or email and return the User."""
    user = db.scalar(
        select(User).where(
            or_(
                User.username == login_data.username,
                User.email == login_data.username,
            )
        )
    )
    if not user or not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


async def save_profile_picture(
    db: Session, current_user: User, file: UploadFile
) -> User:
    """
    Validate and save a user's uploaded profile picture into the uploads folder,
    then update their profile_image URL in the database.
    """
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No file name provided.",
        )

    extension = Path(file.filename).suffix.lower()
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Unsupported file type '{extension}'. "
                f"Allowed types: {', '.join(sorted(ALLOWED_IMAGE_EXTENSIONS))}"
            ),
        )

    if file.content_type and not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file must be an image.",
        )

    # Read file bytes and check size limit
    contents = await file.read()
    if len(contents) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(contents) > MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image size exceeds the 5 MB limit.",
        )

    # Ensure upload directory exists
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    # Delete previous profile image from disk if one exists
    if current_user.profile_image:
        old_filename = Path(current_user.profile_image).name
        old_path = settings.UPLOAD_DIR / old_filename
        if old_path.is_file():
            old_path.unlink()

    # Generate a safe, unique filename so files never collide
    unique_filename = f"user_{current_user.id}_{uuid.uuid4().hex[:10]}{extension}"
    file_path = settings.UPLOAD_DIR / unique_filename
    file_path.write_bytes(contents)

    # Save public static URL path in the database
    current_user.profile_image = f"/uploads/{unique_filename}"
    db.commit()
    db.refresh(current_user)
    return current_user
