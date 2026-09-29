"""Unit tests for AuditService, Broadcaster, and DeviceService."""

import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.adapters.base import ExecutionResult, ExecutionStatus
from app.db.base import Base
from app.models.device import DeviceAsset
from app.rules.models import RuleVerdict, SecurityBlockError, VerdictAction
from app.services.audit_service import AuditLogBroadcaster, AuditService
from app.services.device_service import DeviceService
from app.services.vault import OpenBaoClient


from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

@asynccontextmanager
async def create_test_session() -> AsyncGenerator[AsyncSession, None]:
    """In-memory SQLite async engine for fast unit tests."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest.mark.asyncio
async def test_audit_broadcaster_pub_sub():
    broadcaster = AuditLogBroadcaster()
    assert broadcaster.subscriber_count == 0

    sub_gen = broadcaster.subscribe()
    # Pull first iteration setup
    task = asyncio.create_task(sub_gen.__anext__())
    # Allow subscriber loop to attach
    await asyncio.sleep(0.01)
    assert broadcaster.subscriber_count == 1

    event = {"operator": "admin", "command": "mysql -pSecret123"}
    await broadcaster.broadcast(event)

    received = await asyncio.wait_for(task, timeout=1.0)
    assert received["operator"] == "admin"
    assert received["command"] == "mysql -p [REDACTED_PASSWORD]"
    assert "timestamp" in received

    await sub_gen.aclose()
    await asyncio.sleep(0.01)
    assert broadcaster.subscriber_count == 0


@pytest.mark.asyncio
async def test_device_service_create_device_with_credentials():
    mock_vault = MagicMock(spec=OpenBaoClient)
    mock_vault.write_credentials = AsyncMock(return_value="secret/devices/node-01_12345678")

    device_service = DeviceService(vault_client=mock_vault)

    async with create_test_session() as test_session:
        device = await device_service.create_device(
            session=test_session,
            name="test-server",
            ip_address="192.168.10.50",
            port=22,
            category="server",
            platform="ubuntu",
            auth_type="password",
            credentials={"username": "root", "password": "MySuperSecretPassword"},
        )

        assert device.id is not None
        assert device.name == "test-server"
        assert device.credential_ref == "secret/devices/node-01_12345678"
        mock_vault.write_credentials.assert_called_once()
        # Confirm credentials never stored in device model
        assert not hasattr(device, "password")


@pytest.mark.asyncio
async def test_device_service_execute_command_allowed_and_blocked():
    mock_vault = MagicMock(spec=OpenBaoClient)
    mock_vault.read_credentials = AsyncMock(return_value={"username": "root", "password": "xyz"})

    async with create_test_session() as test_session:
        # Setup device
        device = DeviceAsset(
            name="target-node",
            ip_address="10.0.0.1",
            port=22,
            category="server",
            platform="linux",
            auth_type="password",
            credential_ref="secret/devices/target-node",
            status="online",
        )
        test_session.add(device)
        await test_session.flush()
        await test_session.refresh(device)

        mock_gateway = MagicMock()
        mock_gateway.execute = AsyncMock(
            return_value=ExecutionResult(
                status=ExecutionStatus.SUCCESS,
                stdout="Linux test-node 5.15.0",
                exit_code=0,
                duration_ms=42.0,
                raw_log_path="/tmp/run.log",
            )
        )

        audit_service = AuditService()
        device_service = DeviceService(
            vault_client=mock_vault,
            gateway=mock_gateway,
            audit_service=audit_service,
        )

        # 1. Test allowed command
        res = await device_service.execute_command(
            session=test_session,
            device_id=device.id,
            command="uname -a",
            operator="agent-server",
        )
        assert res.exit_code == 0
        assert "Linux test-node" in res.stdout

        # Verify audit log in db
        logs, count = await audit_service.list_audit_logs(test_session, device_id=device.id)
        assert count == 1
        assert logs[0].command == "uname -a"
        assert logs[0].judgment_action == "ALLOW"
        assert logs[0].operator == "agent-server"

        # 2. Test blocked command
        mock_gateway.execute = AsyncMock(
            side_effect=SecurityBlockError(
                RuleVerdict(
                    action=VerdictAction.BLOCK,
                    matched_rule_id="CMD-LNX-001",
                    reason="Prohibited dangerous command: rm -rf /",
                )
            )
        )

        with pytest.raises(SecurityBlockError):
            await device_service.execute_command(
                session=test_session,
                device_id=device.id,
                command="rm -rf /",
                operator="attacker",
            )

        logs, count = await audit_service.list_audit_logs(test_session, device_id=device.id)
        assert count == 2
        assert logs[0].judgment_action == "BLOCK"
        assert logs[0].matched_rule_id == "CMD-LNX-001"
