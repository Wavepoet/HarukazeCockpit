"""Integration tests for Auth and Users API endpoints."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.db.base import Base
from app.db.session import get_db_session
from app.main import create_app
from app.models.user import User
from app.services.user_service import UserService


@pytest.fixture
def anyio_backend():
    return "asyncio"


@asynccontextmanager
async def setup_test_app():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

    async def override_get_db():
        async with session_maker() as session:
            yield session

    # Bootstrap admin
    async with session_maker() as session:
        await UserService.bootstrap_admin_user(session)

    app = create_app()
    app.dependency_overrides[get_db_session] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client, session_maker

    await engine.dispose()


@pytest.mark.asyncio
async def test_auth_and_user_lifecycle_endpoints() -> None:
    async with setup_test_app() as (client, session_maker):
        # 1. Login with wrong credentials -> 401
        res = await client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "WrongPassword"},
        )
        assert res.status_code == 401

        # 2. Login with correct initial admin password -> 200
        res = await client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": settings.INITIAL_ADMIN_PASSWORD},
        )
        assert res.status_code == 200
        data = res.json()
        assert "access_token" in data
        assert data["username"] == "admin"
        assert data["role"] == "admin"
        admin_token = data["access_token"]
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        # 3. GET /auth/me -> 200
        me_res = await client.get("/api/v1/auth/me", headers=admin_headers)
        assert me_res.status_code == 200
        assert me_res.json()["username"] == "admin"

        # 4. Admin creates new operator account
        create_res = await client.post(
            "/api/v1/users",
            headers=admin_headers,
            json={
                "username": "operator1",
                "password": "OpPass@2026!",
                "role": "operator",
            },
        )
        assert create_res.status_code == 201
        op_user = create_res.json()
        assert op_user["username"] == "operator1"
        assert op_user["role"] == "operator"

        # 5. Operator login -> 200
        op_login = await client.post(
            "/api/v1/auth/login",
            json={"username": "operator1", "password": "OpPass@2026!"},
        )
        assert op_login.status_code == 200
        op_token = op_login.json()["access_token"]
        op_headers = {"Authorization": f"Bearer {op_token}"}

        # 6. Operator tries to list users -> 403 Forbidden
        forbidden_res = await client.get("/api/v1/users", headers=op_headers)
        assert forbidden_res.status_code == 403

        # 7. Operator changes password initially (default allow_password_change=True) -> 200
        pwd_change_res = await client.put(
            "/api/v1/auth/me/password",
            headers=op_headers,
            json={"old_password": "OpPass@2026!", "new_password": "NewOpPass@2026#"},
        )
        assert pwd_change_res.status_code == 200

        # 8. Admin disables allow_password_change specifically for operator1
        patch_res = await client.patch(
            f"/api/v1/users/{op_user['id']}",
            headers=admin_headers,
            json={"allow_password_change": False},
        )
        assert patch_res.status_code == 200
        assert patch_res.json()["allow_password_change"] is False

        # 9. Now operator1 tries to change password -> 403 Forbidden
        pwd_change_res2 = await client.put(
            "/api/v1/auth/me/password",
            headers=op_headers,
            json={"old_password": "NewOpPass@2026#", "new_password": "AnotherOpPass@2026$"},
        )
        assert pwd_change_res2.status_code == 403
        assert "未允许该账号修改密码" in pwd_change_res2.json()["detail"]

        # 10. Admin re-enables allow_password_change for operator1
        patch_res2 = await client.patch(
            f"/api/v1/users/{op_user['id']}",
            headers=admin_headers,
            json={"allow_password_change": True},
        )
        assert patch_res2.status_code == 200
        assert patch_res2.json()["allow_password_change"] is True

        # 11. Operator can now successfully change password again
        pwd_change_res3 = await client.put(
            "/api/v1/auth/me/password",
            headers=op_headers,
            json={"old_password": "NewOpPass@2026#", "new_password": "AnotherOpPass@2026$"},
        )
        assert pwd_change_res3.status_code == 200

        # 12. Operator can login with latest password
        op_new_login = await client.post(
            "/api/v1/auth/login",
            json={"username": "operator1", "password": "AnotherOpPass@2026$"},
        )
        assert op_new_login.status_code == 200

        # 13. Admin deletes operator
        del_res = await client.delete(
            f"/api/v1/users/{op_user['id']}",
            headers=admin_headers,
        )
        assert del_res.status_code == 200
