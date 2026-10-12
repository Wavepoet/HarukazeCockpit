"""API integration tests for device management, execution proxy, and SSE audit streaming."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
from httpx import ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.adapters.base import ExecutionResult, ExecutionStatus
from app.api.v1.audit_logs import get_audit_service
from app.api.v1.devices import get_device_service
from app.db.base import Base
from app.db.session import get_db_session
from app.main import app
from app.rules.models import RuleVerdict, SecurityBlockError, VerdictAction
from app.services.audit_service import AuditLogBroadcaster, AuditService
from app.services.device_service import DeviceService
from app.services.vault import OpenBaoClient


@asynccontextmanager
async def init_test_db() -> AsyncGenerator[async_sessionmaker[AsyncSession], None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    yield session_factory
    await engine.dispose()


@pytest.mark.asyncio
async def test_device_and_audit_api_workflow():
    async with init_test_db() as session_factory:
        mock_vault = MagicMock(spec=OpenBaoClient)
        mock_vault.write_credentials = AsyncMock(return_value="secret/devices/node-web_87654321")
        mock_vault.read_credentials = AsyncMock(return_value={"username": "root", "password": "vault_password"})
        mock_vault.delete_credentials = AsyncMock(return_value=True)

        mock_gateway = MagicMock()
        mock_adapter = MagicMock()
        mock_adapter.__aenter__ = AsyncMock(return_value=mock_adapter)
        mock_adapter.__aexit__ = AsyncMock(return_value=None)
        mock_adapter.check_alive = AsyncMock(return_value=True)
        mock_gateway.create_adapter = MagicMock(return_value=mock_adapter)
        mock_gateway.execute = AsyncMock(
            return_value=ExecutionResult(
                status=ExecutionStatus.SUCCESS,
                stdout="test-node-ok",
                exit_code=0,
                duration_ms=15.0,
                raw_log_path="/data/logs/1/run.log",
                extra={"matched_rule_id": None},
            )
        )

        broadcaster = AuditLogBroadcaster()
        audit_service = AuditService(broadcaster=broadcaster)
        device_service = DeviceService(
            vault_client=mock_vault,
            gateway=mock_gateway,
            audit_service=audit_service,
        )

        async def override_get_db():
            async with session_factory() as session:
                try:
                    yield session
                    await session.commit()
                except Exception:
                    await session.rollback()
                    raise

        app.dependency_overrides[get_db_session] = override_get_db
        app.dependency_overrides[get_device_service] = lambda: device_service
        app.dependency_overrides[get_audit_service] = lambda: audit_service

        transport = ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            # 1. Register a device with write-only credentials
            create_payload = {
                "name": "node-web-01",
                "ip_address": "10.10.10.10",
                "port": 22,
                "category": "server",
                "platform": "ubuntu",
                "auth_type": "password",
                "credentials": {
                    "username": "root",
                    "password": "CleartextPasswordToRedact!",
                },
                "description": "Production Web Node",
            }
            res = await client.post("/api/v1/devices", json=create_payload)
            assert res.status_code == 201
            data = res.json()
            assert data["id"] is not None
            device_id = data["id"]
            assert data["name"] == "node-web-01"
            assert data["credential_ref"] == "secret/devices/node-web_87654321"
            # Verify credentials never leaked in API response
            assert "password" not in data
            assert "credentials" not in data
            mock_vault.write_credentials.assert_called_once()

            # 2. List devices
            res_list = await client.get("/api/v1/devices")
            assert res_list.status_code == 200
            list_data = res_list.json()
            assert list_data["total"] == 1
            assert list_data["items"][0]["name"] == "node-web-01"
            assert "password" not in list_data["items"][0]

            # 3. Test connection probe
            res_conn = await client.post(f"/api/v1/devices/{device_id}/test-connection")
            assert res_conn.status_code == 200
            conn_data = res_conn.json()
            assert conn_data["is_alive"] is True
            assert conn_data["status"] == "online"

            # 4. Command execution proxy: Allowed command
            res_exec = await client.post(
                f"/api/v1/devices/{device_id}/execute",
                json={"command": "uptime", "operator": "admin"},
            )
            assert res_exec.status_code == 200
            exec_data = res_exec.json()
            assert exec_data["status"] == "success"
            assert exec_data["stdout"] == "test-node-ok"
            assert exec_data["exit_code"] == 0

            # 5. Command execution proxy: Blocked command
            mock_gateway.execute = AsyncMock(
                side_effect=SecurityBlockError(
                    RuleVerdict(
                        action=VerdictAction.BLOCK,
                        matched_rule_id="CMD-SEC-099",
                        reason="Drop database is blocked",
                    )
                )
            )
            res_blocked = await client.post(
                f"/api/v1/devices/{device_id}/execute",
                json={"command": "drop database", "operator": "hacker"},
            )
            assert res_blocked.status_code == 403
            err_data = res_blocked.json()
            assert err_data["detail"]["error"] == "SecurityBlockError"
            assert err_data["detail"]["rule_id"] == "CMD-SEC-099"

            # 6. Query audit logs
            res_audit = await client.get("/api/v1/audit-logs")
            assert res_audit.status_code == 200
            audit_data = res_audit.json()
            assert audit_data["total"] == 2
            actions = [item["judgment_action"] for item in audit_data["items"]]
            assert "ALLOW" in actions
            assert "BLOCK" in actions

            # 7. Test SSE Stream handshake
            async with client.stream("GET", "/api/v1/audit-logs/stream?max_events=1") as sse_stream:
                assert sse_stream.status_code == 200
                assert "text/event-stream" in sse_stream.headers["content-type"]
                # Read initial connect event chunk
                async for line in sse_stream.aiter_lines():
                    if line.startswith("event:"):
                        assert "connect" in line
                        break

            # 7.1 Test connection probe success and DB persistence
            res_probe_ok = await client.post(f"/api/v1/devices/{device_id}/test-connection")
            assert res_probe_ok.status_code == 200
            assert res_probe_ok.json()["success"] is True
            assert res_probe_ok.json()["status"] == "online"

            res_get_online = await client.get(f"/api/v1/devices/{device_id}")
            assert res_get_online.json()["status"] == "online"

            # 7.2 Test connection probe failure and DB persistence (unreachable)
            mock_adapter.check_alive = AsyncMock(side_effect=Exception("SSH Connection Refused"))
            res_probe_fail = await client.post(f"/api/v1/devices/{device_id}/test-connection")
            assert res_probe_fail.status_code == 200
            assert res_probe_fail.json()["success"] is False
            assert res_probe_fail.json()["status"] == "unreachable"
            assert "SSH Connection Refused" in res_probe_fail.json()["error"]

            res_get_unreachable = await client.get(f"/api/v1/devices/{device_id}")
            assert res_get_unreachable.json()["status"] == "unreachable"

            # 7.5. Test PATCH update device
            res_patch = await client.patch(
                f"/api/v1/devices/{device_id}",
                json={
                    "name": "node-web-updated",
                    "port": 2222,
                    "protocol": "restconf",
                    "protocol_options": {"tls_verify": False, "base_path": "/restconf/data"},
                    "extra_metadata": {"tags": ["prod", "edge"], "collector_template": "linux-default-inspection"},
                },
            )
            assert res_patch.status_code == 200
            patch_data = res_patch.json()
            assert patch_data["name"] == "node-web-updated"
            assert patch_data["port"] == 2222
            assert patch_data["protocol"] == "restconf"
            assert patch_data["extra_metadata"]["protocol_options"]["tls_verify"] is False
            assert patch_data["extra_metadata"]["tags"] == ["prod", "edge"]
            assert patch_data["extra_metadata"]["collector_template"] == "linux-default-inspection"

            # 8. Delete device
            res_del = await client.delete(f"/api/v1/devices/{device_id}")
            assert res_del.status_code == 204
            mock_vault.delete_credentials.assert_called_once_with("secret/devices/node-web_87654321")

        # Cleanup overrides
        app.dependency_overrides.clear()
