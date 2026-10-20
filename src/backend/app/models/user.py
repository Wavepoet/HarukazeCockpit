"""User identity and system settings models."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class User(Base, TimestampMixin):
    """User account entity with role-based access control."""

    __tablename__ = "users"

    username: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        index=True,
        nullable=False,
        comment="Unique user login name",
    )
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Salted hashed password (Argon2id/Bcrypt)",
    )
    role: Mapped[str] = mapped_column(
        String(20),
        default="operator",
        nullable=False,
        index=True,
        comment="Role: admin or operator",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        comment="Whether user account is active",
    )
    allow_password_change: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        comment="Whether this specific user is allowed to change their password (like Windows User Cannot Change Password)",
    )


class SystemSetting(Base):
    """System dynamic configuration key-value storage."""

    __tablename__ = "system_settings"

    key: Mapped[str] = mapped_column(
        String(128),
        primary_key=True,
        index=True,
        comment="Setting key identifier",
    )
    value: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="",
        comment="Setting value string or JSON",
    )
    description: Mapped[str] = mapped_column(
        String(255),
        nullable=True,
        default="",
        comment="Description of the setting",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )
