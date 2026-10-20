"""Automated test suite for database models, constraints, and sessions."""

from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import check_db_connection, close_db_engine, get_db_session
from app.models import CommandAuditLog, DeviceAsset, SecurityRule


def test_registered_metadata_tables() -> None:
    """Verify all core tables are registered under Base.metadata."""
    table_names = list(Base.metadata.tables.keys())
    assert "device_assets" in table_names
    assert "security_rules" in table_names
    assert "command_audit_logs" in table_names
    assert "users" in table_names
    assert "system_settings" in table_names


def test_user_and_system_setting_models() -> None:
    """Verify User and SystemSetting creation, constraints, and defaults."""
    from app.models import SystemSetting, User

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        user = User(
            username="admin",
            hashed_password="hashed_pass_test",
            role="admin",
            is_active=True,
        )
        session.add(user)

        setting = SystemSetting(
            key="allow_user_password_change",
            value="true",
            description="Allow users to change password",
        )
        session.add(setting)
        session.commit()
        session.refresh(user)
        session.refresh(setting)

        assert user.id is not None
        assert user.username == "admin"
        assert user.role == "admin"
        assert user.created_at is not None

        assert setting.key == "allow_user_password_change"
        assert setting.value == "true"
        assert setting.updated_at is not None

        # Verify username uniqueness
        duplicate_user = User(
            username="admin",
            hashed_password="another_hash",
            role="operator",
        )
        session.add(duplicate_user)
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()


def test_device_asset_schema_and_uniqueness() -> None:
    """Verify DeviceAsset table creation, insertion, and unique constraints."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        # 1. Insert device asset
        device = DeviceAsset(
            name="edge-linux-01",
            ip_address="192.168.10.15",
            port=22,
            category="server",
            platform="ubuntu",
            auth_type="private_key",
            credential_ref="secret/devices/edge-01",
            status="online",
            description="Edge compute node",
            extra_metadata={"region": "ap-east", "env": "prod"},
        )
        session.add(device)
        session.commit()
        session.refresh(device)

        assert device.id is not None
        assert device.name == "edge-linux-01"
        assert device.created_at is not None
        assert device.extra_metadata["region"] == "ap-east"

        # 2. Test unique name constraint
        duplicate = DeviceAsset(
            name="edge-linux-01",
            ip_address="192.168.10.16",
            port=22,
            category="server",
            platform="ubuntu",
            auth_type="private_key",
            credential_ref="secret/devices/edge-02",
        )
        session.add(duplicate)
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()


def test_security_rule_schema_and_json_fields() -> None:
    """Verify SecurityRule fields, JSON array serialization, and uniqueness."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        rule = SecurityRule(
            rule_id="CMD-LNX-001",
            layer="command",
            name="Block Dangerous Wipe",
            target_category="server",
            target_platforms=["linux-all", "ubuntu"],
            env_scope=["prod", "stage"],
            pattern_type="regex",
            pattern=r"^rm\s+-(?:r[fF]|[fF]r)\s+(/|/\*|~)$",
            action="BLOCK",
            risk_level="CRITICAL",
            enabled=True,
            reason="Recursive force deletion at root is prohibited",
        )
        session.add(rule)
        session.commit()
        session.refresh(rule)

        assert rule.id is not None
        assert rule.rule_id == "CMD-LNX-001"
        assert "linux-all" in rule.target_platforms
        assert "prod" in rule.env_scope
        assert rule.action == "BLOCK"
        assert rule.risk_level == "CRITICAL"

        # Duplicate rule_id rejection
        dup_rule = SecurityRule(
            rule_id="CMD-LNX-001",
            layer="command",
            name="Duplicate rule",
            pattern="foo",
            reason="bar",
        )
        session.add(dup_rule)
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()


def test_command_audit_log_relation_and_fields() -> None:
    """Verify CommandAuditLog persistence and device foreign key association."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        device = DeviceAsset(
            name="switch-core-01",
            ip_address="10.0.0.1",
            port=22,
            category="network",
            platform="cisco_ios",
            auth_type="vault_token",
            credential_ref="secret/network/switch-01",
        )
        session.add(device)
        session.commit()
        session.refresh(device)

        audit_log = CommandAuditLog(
            trace_id="wf-trace-8899",
            device_id=device.id,
            operator="Agent-Network",
            command="show running-config",
            matched_rule_id=None,
            judgment_action="ALLOW",
            exit_code=0,
            duration_ms=120,
            log_file_path="data/logs/switch-core-01-8899.log",
            output_snippet="Building configuration...",
        )
        session.add(audit_log)
        session.commit()
        session.refresh(audit_log)

        assert audit_log.id is not None
        assert audit_log.trace_id == "wf-trace-8899"
        assert audit_log.device_id == device.id
        assert audit_log.operator == "Agent-Network"
        assert audit_log.judgment_action == "ALLOW"
        assert audit_log.device.name == "switch-core-01"


@pytest.mark.asyncio
async def test_async_session_generator() -> None:
    """Verify get_db_session yields an AsyncSession instance."""
    session_gen = get_db_session()
    session = await anext(session_gen)
    try:
        assert isinstance(session, AsyncSession)
    finally:
        try:
            await anext(session_gen)
        except StopAsyncIteration:
            pass


@pytest.mark.asyncio
async def test_db_connectivity_check_and_close() -> None:
    """Verify check_db_connection handles success and failure, and close_db_engine."""
    from unittest.mock import MagicMock

    from sqlalchemy.exc import OperationalError

    # 1. Success check
    mock_engine = MagicMock()
    mock_conn = AsyncMock()
    mock_engine.connect.return_value.__aenter__.return_value = mock_conn
    mock_engine.dispose = AsyncMock()

    with patch("app.db.session.engine", mock_engine):
        assert await check_db_connection() is True

    # 2. Failure check
    mock_fail_engine = MagicMock()
    mock_fail_engine.connect.side_effect = OperationalError(
        "Connection refused", {}, Exception()
    )
    with patch("app.db.session.engine", mock_fail_engine):
        assert await check_db_connection() is False

    # 3. Close engine check
    with patch("app.db.session.engine", mock_engine):
        await close_db_engine()
        mock_engine.dispose.assert_awaited_once()
