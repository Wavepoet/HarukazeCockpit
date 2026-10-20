"""Authentication API router."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.core.auth_security import (
    create_access_token,
    hash_password,
    validate_password_complexity,
    verify_password,
)
from app.core.config import settings
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.user import (
    LoginRequest,
    TokenResponse,
    UserPasswordUpdateRequest,
    UserResponse,
)
from app.services.user_service import UserService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> TokenResponse:
    """Authenticate user with username and password, returns Bearer token."""
    user = await UserService.authenticate_user(db, payload.username, payload.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )

    expire_minutes = getattr(settings, "ACCESS_TOKEN_EXPIRE_MINUTES", None) or 120
    token_data = {
        "sub": str(user.id),
        "username": user.username,
        "role": user.role,
    }
    access_token = create_access_token(token_data)

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in_minutes=expire_minutes,
        user_id=user.id,
        username=user.username,
        role=user.role,
        allow_password_change=user.allow_password_change,
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> UserResponse:
    """Fetch current authenticated user profile."""
    return UserResponse.model_validate(current_user)


@router.put("/me/password")
async def update_my_password(
    payload: UserPasswordUpdateRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, str]:
    """Allow user to update own password if permitted by administrator."""
    # 1. If not admin, check if this specific user is allowed to change password (Windows-style)
    if current_user.role != "admin" and not current_user.allow_password_change:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="管理员未允许该账号修改密码，请联系管理员处理",
        )

    # 2. Verify old password
    if not verify_password(payload.old_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="原密码错误",
        )

    # 3. Validate new password complexity
    valid, msg = validate_password_complexity(payload.new_password)
    if not valid:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=msg,
        )

    # 4. Update
    current_user.hashed_password = hash_password(payload.new_password)
    await db.commit()
    return {"message": "密码修改成功"}
