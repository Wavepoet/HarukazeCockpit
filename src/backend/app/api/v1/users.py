"""User management and dynamic security settings API router."""

from __future__ import annotations

from typing import Annotated, Sequence

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user, require_admin
from app.core.config import settings
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.user import (
    PasswordResetRequest,
    SecuritySettingsResponse,
    SecuritySettingsUpdateRequest,
    UserCreateRequest,
    UserResponse,
    UserUpdateRequest,
)
from app.services.user_service import UserService

router = APIRouter(tags=["users"])


# ---------------------------------------------------------
# Security Settings Endpoints
# ---------------------------------------------------------

@router.get("/settings/security", response_model=SecuritySettingsResponse)
async def get_security_settings(
    _: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> SecuritySettingsResponse:
    """Fetch current system password policy and self-service change permissions."""
    val = await UserService.get_setting(db, "allow_user_password_change", "false")
    regex = getattr(settings, "PASSWORD_COMPLEXITY_REGEX", None)
    desc = getattr(settings, "PASSWORD_RULE_DESCRIPTION", "")

    return SecuritySettingsResponse(
        allow_user_password_change=(val.lower() == "true"),
        password_rule_description=desc if regex else "无强度限制",
        password_complexity_enabled=bool(regex),
    )


@router.put("/settings/security", response_model=SecuritySettingsResponse)
async def update_security_settings(
    payload: SecuritySettingsUpdateRequest,
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> SecuritySettingsResponse:
    """Admin updating whether non-admin users can change password."""
    val_str = "true" if payload.allow_user_password_change else "false"
    await UserService.set_setting(
        db,
        "allow_user_password_change",
        val_str,
        description="Whether non-admin users are allowed to change their own password",
    )
    regex = getattr(settings, "PASSWORD_COMPLEXITY_REGEX", None)
    desc = getattr(settings, "PASSWORD_RULE_DESCRIPTION", "")

    return SecuritySettingsResponse(
        allow_user_password_change=payload.allow_user_password_change,
        password_rule_description=desc if regex else "无强度限制",
        password_complexity_enabled=bool(regex),
    )


# ---------------------------------------------------------
# User Management Endpoints (Admin only)
# ---------------------------------------------------------

@router.get("/users", response_model=list[UserResponse])
async def list_users(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> Sequence[User]:
    """List all accounts (admin only)."""
    return await UserService.list_users(db)


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: UserCreateRequest,
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> User:
    """Create new user account (admin only)."""
    user, err = await UserService.create_user(
        db,
        username=payload.username,
        password=payload.password,
        role=payload.role,
        allow_password_change=payload.allow_password_change,
    )
    if err:
        if "已存在" in err:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=err)
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=err)
    return user


@router.patch("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    payload: UserUpdateRequest,
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> User:
    """Update user properties (e.g. allow_password_change, is_active, role) (admin only)."""
    user, err = await UserService.update_user(
        db,
        user_id=user_id,
        role=payload.role,
        is_active=payload.is_active,
        allow_password_change=payload.allow_password_change,
    )
    if err:
        if err == "用户不存在":
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=err)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err)
    return user


@router.delete("/users/{user_id}")
async def delete_user(
    user_id: int,
    current_admin: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, str]:
    """Delete an account (admin only, cannot delete self, must retain at least 1 admin)."""
    ok, err = await UserService.delete_user(db, user_id, current_admin.id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err)
    return {"message": "用户已成功删除"}


@router.put("/users/{user_id}/password")
async def reset_user_password(
    user_id: int,
    payload: PasswordResetRequest,
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, str]:
    """Reset any user's password (admin only)."""
    ok, err = await UserService.reset_password(db, user_id, payload.new_password)
    if not ok:
        if err == "用户不存在":
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=err)
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=err)
    return {"message": "密码重置成功"}
