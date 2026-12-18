"""
Authentication router: User registration and JWT login endpoints.
"""

from fastapi import APIRouter, BackgroundTasks, Depends, status
from sqlalchemy.orm import Session

from database import get_db
from schemas.user import TokenResponse, UserCreate, UserLogin, UserResponse
from services.auth_service import create_access_token
from services.notification_service import send_welcome_notification
from services.user_service import authenticate_user, register_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
def register(
    user_data: UserCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Register a new account and schedule a welcome background notification."""
    user = register_user(db, user_data)
    background_tasks.add_task(send_welcome_notification, user.username, user.email)
    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login and receive a JWT access token",
)
def login(login_data: UserLogin, db: Session = Depends(get_db)):
    """Verify credentials and return a Bearer JWT token."""
    user = authenticate_user(db, login_data)
    access_token = create_access_token(
        data={"sub": str(user.id), "username": user.username, "role": user.role}
    )
    return TokenResponse(access_token=access_token)
