"""
─── User Model ─────────────────────────────────────────────────────────────────
SQLAlchemy ORM model for the `users` table.
Stores authentication credentials and profile info.
"""

from sqlalchemy import Column, String, DateTime, Boolean, Enum as SAEnum
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
import enum

from app.database import Base


class UserRole(str, enum.Enum):
    """Allowed user roles in the Healance platform."""
    NURSE = "nurse"
    DOCTOR = "doctor"
    ADMIN = "admin"
    PATIENT = "patient"


class User(Base):
    """
    User account — maps to the `users` table.

    Fields:
        id          – UUID-style primary key (e.g. 'u_1716600000000')
        full_name   – Display name
        email       – Unique, indexed, used for login
        hashed_password – bcrypt hash
        role        – One of nurse / doctor / admin / patient
        is_active   – Soft-delete flag
        created_at  – Account creation timestamp
        updated_at  – Last profile update
    """
    __tablename__ = "users"

    id = Column(String, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(SAEnum(UserRole), default=UserRole.PATIENT, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc))

    # ── Relationships ─────────────────────────────────────────────────────────
    sensor_data = relationship("SensorData", back_populates="user", lazy="dynamic")

    def __repr__(self):
        return f"<User {self.email} ({self.role.value})>"
