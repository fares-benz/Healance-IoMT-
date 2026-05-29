"""
─── Auth Router ────────────────────────────────────────────────────────────────
Endpoints: POST /auth/register, POST /auth/login
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timezone
import uuid

from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.user import UserRegister, UserLogin, TokenResponse, UserResponse
from app.services.auth_service import (
    hash_password, authenticate_user, create_access_token,
)

router = APIRouter()


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Create a new Healance account with email, password, and role.",
)
def register(data: UserRegister, db: Session = Depends(get_db)):
    """
    Register a new user account.

    - Validates that passwords match
    - Checks for duplicate emails
    - Hashes the password with bcrypt
    - Returns a JWT access token
    """
    # Validate passwords match
    if data.password != data.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Passwords do not match.",
        )

    # Check for existing user
    existing = db.query(User).filter(
        User.email == data.email.lower().strip()
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    # Create user
    user = User(
        id=f"u_{uuid.uuid4().hex[:12]}",
        full_name=data.full_name.strip(),
        email=data.email.lower().strip(),
        hashed_password=hash_password(data.password),
        role=UserRole(data.role.value),
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Issue JWT
    token = create_access_token(data={
        "sub": user.id,
        "email": user.email,
        "role": user.role.value,
    })

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login with email and password",
    description="Authenticate and receive a JWT access token.",
)
def login(data: UserLogin, db: Session = Depends(get_db)):
    """
    Authenticate a user with email and password.

    Returns a JWT access token valid for 8 hours.
    """
    user = authenticate_user(db, data.email, data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(data={
        "sub": user.id,
        "email": user.email,
        "role": user.role.value,
    })

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )