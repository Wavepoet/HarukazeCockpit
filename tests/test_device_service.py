"""Unit tests for DeviceService credential durability, partial merge, and self-healing."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.security import decrypt_credentials, encrypt_credentials
from app.db.base import Base
from app.models.device import DeviceAsset
from app.services.device_service import DeviceService, resolve_device_credentials
from app.services.vault import OpenBaoClient, VaultSecretNotFoundError


@asynccontextmanager
async def create_test_session() -> AsyncGenerator[AsyncSession, None]:
    """Create in-memory SQLite session with table schema and clean teardown."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest.mark.asyncio
async def test_create_device_stores_encrypted_backup():
    mock_vault = MagicMock(spec=OpenBaoClient)
    mock_vault.write_credentials = AsyncMock(return_value="secret/devices/test-srv_11223344")

    service = DeviceService(vault_client=mock_vault)

    async with create_test_session() as session:
        device = await service.create_device(
            session=session,
            name="linux-01",
            ip_address="192.168.1.100",
            port=22,
            category="server",
            platform="linux",
            credentials={"username": "root", "password": "SuperSecretPassword123"},
        )

        assert device.id is not None
        assert device.name == "linux-01"
        assert device.credential_ref == "secret/devices/test-srv_11223344"
        assert device.encrypted_credentials is not None

        # Verify encrypted credentials can be decrypted
        decrypted = decrypt_credentials(device.encrypted_credentials)
        assert decrypted["username"] == "root"
        assert decrypted["password"] == "SuperSecretPassword123"
        assert device.extra_metadata["username"] == "root"


@pytest.mark.asyncio
async def test_update_device_merge_preserves_existing_password():
    mock_vault = MagicMock(spec=OpenBaoClient)
    mock_vault.write_credentials = AsyncMock(return_value="secret/devices/test-srv_new")
    mock_vault.read_credentials = AsyncMock(
        return_value={"username": "root", "password": "OriginalPassword123"}
    )
    mock_vault.delete_credentials = AsyncMock(return_value=True)

    service = DeviceService(vault_client=mock_vault)

    async with create_test_session() as session:
        # Initial device with encrypted backup
        orig_creds = {"username": "root", "password": "OriginalPassword123"}
        device = DeviceAsset(
            name="linux-test",
            ip_address="10.0.0.5",
            port=22,
            category="server",
            protocol="ssh",
            platform="linux",
            credential_ref="secret/devices/test-srv_old",
            encrypted_credentials=encrypt_credentials(orig_creds),
        )
        session.add(device)
        await session.commit()
        await session.refresh(device)

        # Update with empty password and changed port/username
        updated = await service.update_device(
            session=session,
            device_id=device.id,
            port=2222,
            credentials={"username": "root", "password": ""},
        )

        assert updated.port == 2222
        # Check that write_credentials was called with the merged credentials preserving OriginalPassword123
        mock_vault.write_credentials.assert_called_once()
        call_args = mock_vault.write_credentials.call_args[0]
        payload = call_args[1]
        assert payload["username"] == "root"
        assert payload["password"] == "OriginalPassword123"

        # Confirm encrypted backup in DB was also updated with preserved password
        decrypted = decrypt_credentials(updated.encrypted_credentials)
        assert decrypted["password"] == "OriginalPassword123"


@pytest.mark.asyncio
async def test_update_device_omitted_credentials_preserves_vault():
    mock_vault = MagicMock(spec=OpenBaoClient)
    mock_vault.write_credentials = AsyncMock()

    service = DeviceService(vault_client=mock_vault)

    async with create_test_session() as session:
        device = DeviceAsset(
            name="router-01",
            ip_address="10.0.0.1",
            port=22,
            category="network",
            protocol="ssh",
            platform="cisco_ios",
            credential_ref="secret/devices/router-01_ref",
            encrypted_credentials=encrypt_credentials({"username": "admin", "password": "cisco_pass"}),
        )
        session.add(device)
        await session.commit()
        await session.refresh(device)

        # Update only description without credentials
        updated = await service.update_device(
            session=session,
            device_id=device.id,
            description="Updated router description",
            credentials=None,
        )

        assert updated.description == "Updated router description"
        assert updated.credential_ref == "secret/devices/router-01_ref"
        mock_vault.write_credentials.assert_not_called()


@pytest.mark.asyncio
async def test_resolve_credentials_self_healing_from_backup():
    mock_vault = MagicMock(spec=OpenBaoClient)
    # Simulate OpenBao losing the secret (e.g. after container restart / 404)
    mock_vault.read_credentials = AsyncMock(side_effect=VaultSecretNotFoundError("Secret not found", 404))
    mock_vault.write_credentials = AsyncMock(return_value="secret/devices/rehydrated_ref")

    service = DeviceService(vault_client=mock_vault)

    async with create_test_session() as session:
        backed_up_creds = {"username": "root", "password": "HealedPassword789"}
        device = DeviceAsset(
            name="healed-node",
            ip_address="192.168.1.50",
            port=22,
            category="server",
            protocol="ssh",
            platform="linux",
            credential_ref="secret/devices/missing_ref",
            encrypted_credentials=encrypt_credentials(backed_up_creds),
        )
        session.add(device)
        await session.commit()
        await session.refresh(device)

        # Resolve credentials should catch 404 and re-hydrate from DB backup
        creds = await service.resolve_credentials(session=session, device=device)

        assert creds["username"] == "root"
        assert creds["password"] == "HealedPassword789"
        # Auto-rehydration wrote the secret back to OpenBao
        mock_vault.write_credentials.assert_called_once()
        # Device's credential_ref in DB was updated to the new ref
        assert device.credential_ref == "secret/devices/rehydrated_ref"
