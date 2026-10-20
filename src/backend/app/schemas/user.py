"""Pydantic schemas for authentication and user management."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TokenResponse(BaseModel):
    """JWT Bearer token response."""

    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user_id: int
    username: str
    role: str
    allow_password_change: bool = True


class LoginRequest(BaseModel):
    """User login request payload."""

    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1)


class UserCreateRequest(BaseModel):
    """Admin user creation payload."""

    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1)
    role: Literal["admin", "operator"] = "operator"
    allow_password_change: bool = True


class UserUpdateRequest(BaseModel):
    """Admin updating user attributes."""

    role: Literal["admin", "operator"] | None = None
    is_active: bool | None = None
    allow_password_change: bool | None = None


class UserResponse(BaseModel):
    """User account public profile."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    role: str
    is_active: bool
    allow_password_change: bool
    created_at: datetime
    updated_at: datetime


class PasswordResetRequest(BaseModel):
    """Admin resetting another user's password."""

    new_password: str = Field(..., min_length=1)


class UserPasswordUpdateRequest(BaseModel):
    """User updating own password."""

    old_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=1)


class SecuritySettingsResponse(BaseModel):
    """Global security settings status."""

    allow_user_password_change: bool
    password_rule_description: str
    password_complexity_enabled: bool


class SecuritySettingsUpdateRequest(BaseModel):
    """Admin updating global security settings."""

    allow_user_password_change: bool
