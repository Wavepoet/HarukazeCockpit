"""Tests for UserService bootstrap and reset_admin CLI."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.cli.reset_admin import reset_admin_password
from app.db.base import Base
from app.models.user import User
from app.services.user_service import UserService


@asynccontextmanager
async def create_test_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with session_maker() as session:
        yield session

    await engine.dispose()


@pytest.mark.asyncio
async def test_bootstrap_admin_user() -> None:
    async with create_test_session() as session:
        # 1. First bootstrap creates admin
        admin = await UserService.bootstrap_admin_user(session)
        assert admin is not None
        assert admin.username == "admin"
        assert admin.role == "admin"

        # 2. Second bootstrap skips re-creation
        admin2 = await UserService.bootstrap_admin_user(session)
        assert admin2.id == admin.id


@pytest.mark.asyncio
async def test_user_service_crud_and_safety() -> None:
    async with create_test_session() as session:
        admin = await UserService.bootstrap_admin_user(session)

        # Create operator with valid password
        op, err = await UserService.create_user(
            session, "operator1", "Op1Pass@2026", role="operator"
        )
        assert err is None
        assert op is not None
        assert op.username == "operator1"
        assert op.role == "operator"

        # Create operator with duplicate name
        dup, err = await UserService.create_user(
            session, "operator1", "Op1Pass@2026", role="operator"
        )
        assert dup is None
        assert "已存在" in err

        # Create operator with weak password
        weak, err = await UserService.create_user(
            session, "operator2", "123", role="operator"
        )
        assert weak is None
        assert "密码必须至少包含" in err

        # Test authentication
        auth_ok = await UserService.authenticate_user(
            session, "operator1", "Op1Pass@2026"
        )
        assert auth_ok is not None
        assert auth_ok.id == op.id

        auth_fail = await UserService.authenticate_user(
            session, "operator1", "WrongPass@2026"
        )
        assert auth_fail is None

        # Safety: admin cannot delete self
        del_ok, del_err = await UserService.delete_user(
            session, admin.id, admin.id
        )
        assert del_ok is False
        assert "不能删除自身" in del_err

        # Delete operator succeeds
        del_ok, del_err = await UserService.delete_user(
            session, op.id, admin.id
        )
        assert del_ok is True
        assert del_err is None


@pytest.mark.asyncio
async def test_reset_admin_password_cli(monkeypatch) -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    test_session_maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    monkeypatch.setattr("app.cli.reset_admin.async_session_maker", test_session_maker)

    # 1. Reset for non-existent admin -> creates admin
    ok = await reset_admin_password("admin", "AdminNew@2026!")
    assert ok is True

    # 2. Reset with weak password -> fails
    fail = await reset_admin_password("admin", "weak")
    assert fail is False

    # 3. Reset existing admin password
    ok2 = await reset_admin_password("admin", "AdminUpdated@2026#")
    assert ok2 is True

    await engine.dispose()
