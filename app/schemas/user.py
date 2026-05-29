"""
─── User Schemas ───────────────────────────────────────────────────────────────
Pydantic models for request validation and response serialization.
"""

from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime
from enum import Enum


# ── Role enum (mirrors the SQLAlchemy model) ──────────────────────────────────
class UserRoleEnum(str, Enum):
    nurse = "nurse"
    doctor = "doctor"
    admin = "admin"
    patient = "patient"


# ═══════════════════════════════════════════════════════════════════════════════
#  Request schemas
# ═══════════════════════════════════════════════════════════════════════════════

class UserRegister(BaseModel):
    """POST /auth/register — create a new account."""
    full_name: str = Field(..., min_length=2, max_length=100, examples=["Dr. Sarah Mitchell"])
    email: EmailStr = Field(..., examples=["sarah@healance.io"])
    password: str = Field(..., min_length=8, max_length=128, examples=["securePass123"])
    confirm_password: str = Field(..., min_length=8, examples=["securePass123"])
    role: UserRoleEnum = Field(default=UserRoleEnum.patient, examples=["doctor"])


class UserLogin(BaseModel):
    """POST /auth/login — authenticate with email + password."""
    email: EmailStr = Field(..., examples=["demo@healance.io"])
    password: str = Field(..., examples=["demo1234"])


class UserUpdate(BaseModel):
    """PATCH /users/me — update profile fields."""
    full_name: Optional[str] = Field(None, min_length=2, max_length=100)
    role: Optional[UserRoleEnum] = None


# ═══════════════════════════════════════════════════════════════════════════════
#  Response schemas
# ═══════════════════════════════════════════════════════════════════════════════

class UserResponse(BaseModel):
    """Safe user object returned by the API (no password hash)."""
    id: str
    full_name: str
    email: str
    role: UserRoleEnum
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    """JWT token returned after login or register."""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class MessageResponse(BaseModel):
    """Generic message response."""
    message: str
    detail: Optional[str] = None

