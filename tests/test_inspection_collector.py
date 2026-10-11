"""Unit and integration test suite for inspection command profiles, device binding, and snapshot collector."""

import hashlib
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session

from app.adapters.base import ExecutionResult, ExecutionStatus
from app.adapters.gateway import DeviceAdapterGateway
from app.db.base import Base
from app.models.device import DeviceAsset
from app.models.inspection import DeviceSnapshot, InspectionProfile
from app.services.snapshot.collector import (
    SnapshotCollectorService,
    SnapshotPhase,
    SnapshotStatus,
    slugify_command,
)
from app.services.snapshot.defaults import (
    get_builtin_profile_by_name,
    get_builtin_profiles,
)


def test_registered_inspection_metadata_tables() -> None:
    """Verify inspection_profiles and device_snapshots are registered in Base.metadata."""
    tables = Base.metadata.tables.keys()
    assert "inspection_profiles" in tables
    assert "device_snapshots" in tables
    assert "device_assets" in tables


def test_builtin_profiles_definitions() -> None:
    """Verify pre-seeded built-in profiles are correctly defined and immutable."""
    profiles = get_builtin_profiles()
    assert len(profiles) >= 3

    names = {p["name"] for p in profiles}
    assert "cisco-default-inspection" in names
    assert "huawei-default-inspection" in names
    assert "linux-default-inspection" in names

    cisco_prof = get_builtin_profile_by_name("cisco-default-inspection")
    assert cisco_prof is not None
    assert cisco_prof["is_builtin"] is True
    assert any(cmd["command"] == "show running-config" for cmd in cisco_prof["commands"])

    # Modifying returned dict should not affect original
    cisco_prof["name"] = "tampered"
    fresh_cisco = get_builtin_profile_by_name("cisco-default-inspection")
    assert fresh_cisco is not None
    assert fresh_cisco["name"] == "cisco-default-inspection"

    # Non-existent profile
    assert get_builtin_profile_by_name("non-existent-profile") is None


def test_inspection_profile_crud_and_uniqueness() -> None:
    """Verify InspectionProfile schema, CRUD, and unique name constraint in SQLite."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        profile = InspectionProfile(
            name="custom-linux-monitoring",
            description="Custom Linux inspection profile",
            target_platform="linux",
            is_builtin=False,
            commands=[
                {"command": "ip a", "timeout_sec": 10, "is_critical": True},
                {"command": "df -h", "timeout_sec": 10, "is_critical": False},
            ],
        )
        session.add(profile)
        session.commit()
        session.refresh(profile)

        assert profile.id is not None
        assert profile.name == "custom-linux-monitoring"
        assert len(profile.commands) == 2
        assert profile.is_builtin is False

        # Test duplicate name constraint
        duplicate = InspectionProfile(
            name="custom-linux-monitoring",
            description="Duplicate name",
            target_platform="linux",
            commands=[],
        )
        session.add(duplicate)
        with pytest.raises(IntegrityError):
            session.commit()


def test_device_asset_inspection_profile_relationship() -> None:
    """Verify DeviceAsset optional association with InspectionProfile."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        # Create profile
        profile = InspectionProfile(
            name="cisco-core-profile",
            target_platform="cisco",
            is_builtin=False,
            commands=[{"command": "show running-config", "timeout_sec": 60}],
        )
        session.add(profile)
        session.commit()

        # Create device bound to profile
        device = DeviceAsset(
            name="sw-core-01",
            ip_address="10.0.0.1",
            port=22,
            category="network",
            platform="cisco_ios",
            auth_type="password",
            credential_ref="secret/sw01",
            inspection_profile_id=profile.id,
        )
        session.add(device)
        session.commit()
        session.refresh(device)

        assert device.inspection_profile_id == profile.id
        assert device.inspection_profile is not None
        assert device.inspection_profile.name == "cisco-core-profile"

        # Create device with blank/null profile
        unconfigured_device = DeviceAsset(
            name="sw-access-uninspected",
            ip_address="10.0.0.2",
            port=22,
            category="network",
            platform="cisco_ios",
            auth_type="password",
            credential_ref="secret/sw02",
            inspection_profile_id=None,
        )
        session.add(unconfigured_device)
        session.commit()
        session.refresh(unconfigured_device)

        assert unconfigured_device.inspection_profile_id is None
        assert unconfigured_device.inspection_profile is None


def test_slugify_command() -> None:
    """Verify command slugification generates clean, safe strings."""
    assert slugify_command("show running-config") == "show_running-config"
    assert slugify_command("ip a && ip route") == "ip_a_ip_route"
    assert slugify_command("  display   current-configuration  ") == "display_current-configuration"
    assert slugify_command("") == "command"


@pytest.mark.anyio
async def test_collector_skip_on_blank_policy(tmp_path: Path) -> None:
    """Verify that devices with inspection_profile_id=None are strictly skipped without issuing commands."""
    mock_gateway = AsyncMock(spec=DeviceAdapterGateway)
    collector = SnapshotCollectorService(
        session=None,
        gateway=mock_gateway,
        base_snapshot_dir=tmp_path,
    )

    device_unconfigured = DeviceAsset(
        id=99,
        name="server-no-profile",
        ip_address="192.168.1.100",
        port=22,
        category="server",
        platform="ubuntu",
        auth_type="private_key",
        credential_ref="secret/s99",
        inspection_profile_id=None,
    )

    result = await collector.collect(
        device=device_unconfigured,
        trace_id="trace_test_skip_001",
        phase=SnapshotPhase.PRE_CHECK.value,
    )

    # Must be SKIPPED
    assert result.status == SnapshotStatus.SKIPPED
    assert result.profile_name is None
    assert "skipped safely" in result.message
    assert len(result.snapshots) == 0

    # Ensure gateway was NEVER called
    mock_gateway.execute.assert_not_called()


@pytest.mark.anyio
async def test_collector_successful_snapshot_execution(tmp_path: Path) -> None:
    """Verify end-to-end execution of a profile, physical file writing, and SHA-256 calculation."""
    async_engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async_session_factory = async_sessionmaker(async_engine, expire_on_commit=False)

    async with async_session_factory() as session:
        # Pre-seed profile
        profile = InspectionProfile(
            name="linux-snapshot-test",
            target_platform="linux",
            is_builtin=False,
            commands=[
                {"command": "ip a", "timeout_sec": 10, "is_critical": True},
                {"command": "df -h", "timeout_sec": 10, "is_critical": False},
            ],
        )
        session.add(profile)
        await session.commit()
        await session.refresh(profile)

        # Create device
        device = DeviceAsset(
            name="host-prod-01",
            ip_address="172.16.0.10",
            port=22,
            category="server",
            platform="ubuntu",
            auth_type="private_key",
            credential_ref="secret/h01",
            inspection_profile_id=profile.id,
        )
        session.add(device)
        await session.commit()
        await session.refresh(device)

        # Mock gateway responses
        mock_gateway = AsyncMock(spec=DeviceAdapterGateway)

        async def mock_execute(device, cmd, **kwargs):
            if cmd == "ip a":
                output = "1: lo: <LOOPBACK> mtu 65536\n2: eth0: <BROADCAST,MULTICAST> inet 172.16.0.10/24\n"
            else:
                output = "Filesystem      Size  Used Avail Use% Mounted on\n/dev/sda1        50G   10G   40G  20% /\n"
            return ExecutionResult(
                status=ExecutionStatus.SUCCESS,
                stdout=output,
                stderr="",
                exit_code=0,
                duration_ms=45.0,
            )

        mock_gateway.execute.side_effect = mock_execute

        collector = SnapshotCollectorService(
            session=session,
            gateway=mock_gateway,
            base_snapshot_dir=tmp_path,
        )

        trace_id = "trace_run_success_001"
        result = await collector.collect(
            device=device,
            trace_id=trace_id,
            phase=SnapshotPhase.PRE_CHECK.value,
        )

        assert result.status == SnapshotStatus.COLLECTED
        assert result.profile_name == "linux-snapshot-test"
        assert len(result.snapshots) == 2

        # Verify physical file existence and content
        snap_ip = result.snapshots[0]
        assert snap_ip.command == "ip a"
        assert Path(snap_ip.file_path).is_file()
        assert Path(snap_ip.file_path).read_text(encoding="utf-8").startswith("1: lo:")

        expected_hash = hashlib.sha256(
            Path(snap_ip.file_path).read_text(encoding="utf-8").encode("utf-8")
        ).hexdigest()
        assert snap_ip.sha256_hash == expected_hash

        # Verify DB records
        from sqlalchemy import select

        stmt = select(DeviceSnapshot).where(DeviceSnapshot.trace_id == trace_id)
        db_records = (await session.execute(stmt)).scalars().all()
        assert len(db_records) == 2
        assert db_records[0].sha256_hash == expected_hash
        assert db_records[0].phase == SnapshotPhase.PRE_CHECK.value

    await async_engine.dispose()


@pytest.mark.anyio
async def test_collector_with_file_driven_template(tmp_path: Path) -> None:
    """Verify SnapshotCollectorService resolves commands from CollectorTemplateManager via extra_metadata."""
    from app.services.snapshot.template_manager import CollectorTemplateManager

    collectors_dir = tmp_path / "collectors"
    collectors_dir.mkdir()
    (collectors_dir / "linux-file.yaml").write_text(
        """
name: linux-custom-file
platform: linux
commands:
  - command: uname -r
    timeout_sec: 12
    is_critical: true
""",
        encoding="utf-8",
    )

    tpl_manager = CollectorTemplateManager(collectors_dir=collectors_dir)
    mock_gateway = AsyncMock(spec=DeviceAdapterGateway)
    mock_gateway.execute.return_value = ExecutionResult(
        status=ExecutionStatus.SUCCESS,
        stdout="6.8.0-generic\n",
        stderr="",
        exit_code=0,
        duration_ms=15.0,
    )

    collector = SnapshotCollectorService(
        session=None,
        gateway=mock_gateway,
        base_snapshot_dir=tmp_path / "snapshots",
        template_manager=tpl_manager,
    )

    device = DeviceAsset(
        id=42,
        name="server-file-tpl",
        ip_address="192.168.1.42",
        port=22,
        category="server",
        platform="linux",
        auth_type="password",
        credential_ref="secret/s42",
        extra_metadata={"collector_template": "linux-custom-file"},
    )

    result = await collector.collect(
        device=device,
        trace_id="trace_file_tpl_001",
    )

    assert result.status == SnapshotStatus.COLLECTED
    assert result.profile_name == "linux-custom-file"
    assert len(result.snapshots) == 1
    assert result.snapshots[0].command == "uname -r"
    mock_gateway.execute.assert_called_once()

