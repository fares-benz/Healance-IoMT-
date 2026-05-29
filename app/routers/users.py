"""
─── Users Router ───────────────────────────────────────────────────────────────
Endpoints: GET /users/me, PATCH /users/me, DELETE /users/me
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.user import UserResponse, UserUpdate, MessageResponse
from app.services.auth_service import get_current_user

router = APIRouter()


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user profile",
    description="Returns the authenticated user's profile information.",
)
def get_profile(current_user: User = Depends(get_current_user)):
    """
    Get the current authenticated user's profile.

    Requires a valid JWT Bearer token.
    """
    return UserResponse.model_validate(current_user)


@router.patch(
    "/me",
    response_model=UserResponse,
    summary="Update current user profile",
    description="Update profile fields (full_name, role) for the authenticated user.",
)
def update_profile(
    data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Update the authenticated user's profile.

    Only provided fields will be updated (partial update).
    """
    if data.full_name is not None:
        current_user.full_name = data.full_name.strip()
    if data.role is not None:
        current_user.role = UserRole(data.role.value)

    current_user.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(current_user)

    return UserResponse.model_validate(current_user)


@router.delete(
    "/me",
    response_model=MessageResponse,
    summary="Deactivate account",
    description="Soft-delete the authenticated user's account.",
)
def deactivate_account(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Soft-delete the user account (sets is_active = False)."""
    current_user.is_active = False
    current_user.updated_at = datetime.now(timezone.utc)
    db.commit()
    return MessageResponse(message="Account deactivated successfully.")