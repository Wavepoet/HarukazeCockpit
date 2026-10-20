"""User and authentication business logic service."""

from __future__ import annotations

import logging
from typing import Sequence

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_security import (
    create_access_token,
    hash_password,
    validate_password_complexity,
    verify_password,
)
from app.core.config import settings
from app.models.user import SystemSetting, User

logger = logging.getLogger(__name__)


class UserService:
    """Service providing user lifecycle, authentication, and security settings."""

    @staticmethod
    async def bootstrap_admin_user(session: AsyncSession) -> User | None:
        """Create root admin user if no admin exists in database."""
        result = await session.execute(
            select(User).where(User.role == "admin").limit(1)
        )
        existing_admin = result.scalar_one_or_none()
        if existing_admin is not None:
            logger.info("Admin user already exists (%s). Skipping bootstrap.", existing_admin.username)
            return existing_admin

        username = settings.INITIAL_ADMIN_USERNAME or "admin"
        password = settings.INITIAL_ADMIN_PASSWORD or "Admin@Hzrukaze2026!"
        hashed = hash_password(password)

        admin_user = User(
            username=username,
            hashed_password=hashed,
            role="admin",
            is_active=True,
        )
        session.add(admin_user)

        # Also initialize default system setting for allow_user_password_change if absent
        setting_res = await session.execute(
            select(SystemSetting).where(SystemSetting.key == "allow_user_password_change")
        )
        if setting_res.scalar_one_or_none() is None:
            session.add(
                SystemSetting(
                    key="allow_user_password_change",
                    value="false",
                    description="Whether non-admin users are allowed to change their own password",
                )
            )

        await session.commit()
        await session.refresh(admin_user)
        logger.info("Bootstrapped initial admin user: %s", username)
        return admin_user

    @staticmethod
    async def authenticate_user(
        session: AsyncSession, username: str, password: str
    ) -> User | None:
        """Authenticate user against username and password hash."""
        result = await session.execute(
            select(User).where(User.username == username, User.is_active.is_(True))
        )
        user = result.scalar_one_or_none()
        if user is None:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        return user

    @staticmethod
    async def get_by_id(session: AsyncSession, user_id: int) -> User | None:
        """Fetch user by primary key."""
        return await session.get(User, user_id)

    @staticmethod
    async def get_by_username(session: AsyncSession, username: str) -> User | None:
        """Fetch user by username."""
        result = await session.execute(select(User).where(User.username == username))
        return result.scalar_one_or_none()

    @staticmethod
    async def list_users(session: AsyncSession) -> Sequence[User]:
        """List all users ordered by ID."""
        result = await session.execute(select(User).order_by(User.id))
        return result.scalars().all()

    @staticmethod
    async def create_user(
        session: AsyncSession,
        username: str,
        password: str,
        role: str = "operator",
        allow_password_change: bool = True,
    ) -> tuple[User | None, str | None]:
        """Create new user account after validating password complexity."""
        # 1. Check existing
        existing = await UserService.get_by_username(session, username)
        if existing is not None:
            return None, f"用户名 '{username}' 已存在"

        # 2. Check password complexity
        valid, msg = validate_password_complexity(password)
        if not valid:
            return None, msg

        # 3. Create
        user = User(
            username=username,
            hashed_password=hash_password(password),
            role=role if role in ("admin", "operator") else "operator",
            is_active=True,
            allow_password_change=allow_password_change,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user, None

    @staticmethod
    async def update_user(
        session: AsyncSession,
        user_id: int,
        role: str | None = None,
        is_active: bool | None = None,
        allow_password_change: bool | None = None,
    ) -> tuple[User | None, str | None]:
        """Update user account settings."""
        user = await session.get(User, user_id)
        if user is None:
            return None, "用户不存在"

        if role is not None and role in ("admin", "operator"):
            user.role = role
        if is_active is not None:
            user.is_active = is_active
        if allow_password_change is not None:
            user.allow_password_change = allow_password_change

        await session.commit()
        await session.refresh(user)
        return user, None

    @staticmethod
    async def delete_user(
        session: AsyncSession, target_user_id: int, current_admin_id: int
    ) -> tuple[bool, str | None]:
        """Delete user account with safety constraints."""
        if target_user_id == current_admin_id:
            return False, "管理员不能删除自身当前账号"

        target = await session.get(User, target_user_id)
        if target is None:
            return False, "用户不存在"

        if target.role == "admin":
            # Check remaining admins
            res = await session.execute(
                select(User).where(User.role == "admin", User.is_active.is_(True))
            )
            admins = res.scalars().all()
            if len(admins) <= 1:
                return False, "系统至少需保留一名有效管理员"

        await session.delete(target)
        await session.commit()
        return True, None

    @staticmethod
    async def reset_password(
        session: AsyncSession, user_id: int, new_password: str
    ) -> tuple[bool, str | None]:
        """Reset user password directly (admin operation)."""
        valid, msg = validate_password_complexity(new_password)
        if not valid:
            return False, msg

        user = await session.get(User, user_id)
        if user is None:
            return False, "用户不存在"

        user.hashed_password = hash_password(new_password)
        await session.commit()
        return True, None

    @staticmethod
    async def get_setting(session: AsyncSession, key: str, default: str = "") -> str:
        """Get system setting value."""
        res = await session.execute(select(SystemSetting).where(SystemSetting.key == key))
        setting = res.scalar_one_or_none()
        return setting.value if setting is not None else default

    @staticmethod
    async def set_setting(
        session: AsyncSession, key: str, value: str, description: str = ""
    ) -> None:
        """Set or update system setting value."""
        res = await session.execute(select(SystemSetting).where(SystemSetting.key == key))
        setting = res.scalar_one_or_none()
        if setting is None:
            setting = SystemSetting(key=key, value=value, description=description)
            session.add(setting)
        else:
            setting.value = value
            if description:
                setting.description = description
        await session.commit()
