"""Device Asset Management and Execution Proxy service."""

from __future__ import annotations

import logging
import re
import time
import uuid
from typing import Any

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.base import ExecutionResult
from app.adapters.gateway import DeviceAdapterGateway
from app.models.device import DeviceAsset
from app.rules.engine import RuleEngine
from app.rules.models import ApprovalRequiredError, SecurityBlockError
from app.rules.registry import RuleRegistry
from app.rules.sync import find_project_rules_dir
from app.rules.yaml_store import load_rules_from_directory
from app.services.audit_service import AuditService
from app.services.vault import OpenBaoClient, get_vault_client

logger = logging.getLogger(__name__)


class DeviceNotFoundError(Exception):
    """Raised when the requested device asset is not found."""


class DeviceService:
    """Business service orchestrating device assets, OpenBao credentials, and execution proxy."""

    def __init__(
        self,
        vault_client: OpenBaoClient | None = None,
        gateway: DeviceAdapterGateway | None = None,
        audit_service: AuditService | None = None,
        rule_engine: RuleEngine | None = None,
    ):
        self.vault_client = vault_client or get_vault_client()
        self.audit_service = audit_service or AuditService()

        # Initialize or reuse rule engine and gateway
        if rule_engine is None:
            try:
                rules_dir = find_project_rules_dir()
                rules = load_rules_from_directory(rules_dir)
                rule_engine = RuleEngine(registry=RuleRegistry(rules))
            except Exception as exc:  # noqa: BLE001
                logger.warning("Failed to load disk rules, starting with empty RuleEngine: %s", exc)
                rule_engine = RuleEngine()
        self.rule_engine = rule_engine

        self.gateway = gateway or DeviceAdapterGateway(rule_engine=self.rule_engine)

    async def create_device(
        self,
        session: AsyncSession,
        name: str,
        ip_address: str,
        port: int = 22,
        category: str = "server",
        protocol: str = "ssh",
        platform: str = "linux",
        auth_type: str = "private_key",
        credential_ref: str | None = None,
        credentials: dict[str, Any] | None = None,
        description: str | None = None,
        protocol_options: dict[str, Any] | None = None,
        extra_metadata: dict[str, Any] | None = None,
    ) -> DeviceAsset:
        """Create a new device asset, storing credentials in OpenBao and retaining only the reference in PostgreSQL."""
        final_credential_ref = credential_ref

        if credentials:
            clean_name = re.sub(r"[^\w\.-]", "_", name).strip(".") or "device"
            secret_subpath = f"devices/{clean_name}_{uuid.uuid4().hex[:8]}"
            final_credential_ref = await self.vault_client.write_credentials(secret_subpath, credentials)

        if not final_credential_ref:
            raise ValueError("Either credentials or an existing credential_ref must be provided")

        merged_meta = dict(extra_metadata or {})
        if protocol_options:
            merged_meta["protocol_options"] = protocol_options

        device = DeviceAsset(
            name=name,
            ip_address=ip_address,
            port=port,
            category=category,
            protocol=protocol or "ssh",
            platform=platform,
            auth_type=auth_type,
            credential_ref=final_credential_ref,
            description=description,
            extra_metadata=merged_meta,
            status="offline",
        )

        session.add(device)
        await session.commit()
        await session.refresh(device)
        logger.info("Registered device asset %s (ID: %d, protocol: %s, ref: %s)", device.name, device.id, device.protocol, device.credential_ref)
        return device

    async def update_device(
        self,
        session: AsyncSession,
        device_id: int,
        name: str | None = None,
        ip_address: str | None = None,
        port: int | None = None,
        category: str | None = None,
        protocol: str | None = None,
        platform: str | None = None,
        auth_type: str | None = None,
        credential_ref: str | None = None,
        credentials: dict[str, Any] | None = None,
        status: str | None = None,
        description: str | None = None,
        protocol_options: dict[str, Any] | None = None,
        extra_metadata: dict[str, Any] | None = None,
    ) -> DeviceAsset:
        """Update an existing device asset, updating metadata and optionally writing new credentials into OpenBao."""
        device = await self.get_device(session, device_id)
        if not device:
            raise DeviceNotFoundError(f"Device asset {device_id} not found")

        if name is not None and name.strip() and name.strip() != device.name:
            clean_new_name = name.strip()
            conflict_stmt = select(DeviceAsset).where(DeviceAsset.name == clean_new_name, DeviceAsset.id != device_id)
            conflict_res = await session.execute(conflict_stmt)
            if conflict_res.scalar_one_or_none():
                raise ValueError(f"Device asset with name '{clean_new_name}' already exists")
            device.name = clean_new_name

        if ip_address is not None:
            device.ip_address = ip_address.strip()
        if port is not None:
            device.port = port
        if category is not None:
            device.category = category
        if protocol is not None:
            device.protocol = protocol
        if platform is not None:
            device.platform = platform
        if auth_type is not None:
            device.auth_type = auth_type
        if status is not None:
            device.status = status
        if description is not None:
            device.description = description

        if extra_metadata is not None:
            current_meta = dict(device.extra_metadata or {})
            current_meta.update(extra_metadata)
            device.extra_metadata = current_meta

        if protocol_options is not None:
            current_meta = dict(device.extra_metadata or {})
            current_meta["protocol_options"] = protocol_options
            device.extra_metadata = current_meta

        if credentials:
            clean_name = re.sub(r"[^\w\.-]", "_", device.name).strip(".") or "device"
            secret_subpath = f"devices/{clean_name}_{uuid.uuid4().hex[:8]}"
            new_ref = await self.vault_client.write_credentials(secret_subpath, credentials)
            old_ref = device.credential_ref
            if old_ref and old_ref != new_ref:
                try:
                    await self.vault_client.delete_credentials(old_ref)
                except Exception as exc:  # noqa: BLE001
                    logger.warning("Failed to purge old credential %s: %s", old_ref, exc)
            device.credential_ref = new_ref
        elif credential_ref is not None:
            device.credential_ref = credential_ref

        await session.commit()
        await session.refresh(device)
        logger.info("Updated device asset %s (ID: %d, ref: %s)", device.name, device.id, device.credential_ref)
        return device

    async def get_device(self, session: AsyncSession, device_id: int) -> DeviceAsset | None:
        """Retrieve a device asset by primary key ID."""
        stmt = select(DeviceAsset).where(DeviceAsset.id == device_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_devices(
        self,
        session: AsyncSession,
        category: str | None = None,
        platform: str | None = None,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[DeviceAsset], int]:
        """List device assets with optional filtering and pagination."""
        stmt = select(DeviceAsset)
        count_stmt = select(func.count(DeviceAsset.id))

        if category is not None:
            stmt = stmt.where(DeviceAsset.category == category)
            count_stmt = count_stmt.where(DeviceAsset.category == category)
        if platform is not None:
            stmt = stmt.where(DeviceAsset.platform == platform)
            count_stmt = count_stmt.where(DeviceAsset.platform == platform)
        if status is not None:
            stmt = stmt.where(DeviceAsset.status == status)
            count_stmt = count_stmt.where(DeviceAsset.status == status)

        total_res = await session.execute(count_stmt)
        total = total_res.scalar_one()

        stmt = stmt.order_by(desc(DeviceAsset.id)).limit(limit).offset(offset)
        result = await session.execute(stmt)
        devices = list(result.scalars().all())

        return devices, total

    async def delete_device(self, session: AsyncSession, device_id: int) -> bool:
        """Delete device asset and permanently purge its credentials from OpenBao."""
        device = await self.get_device(session, device_id)
        if not device:
            return False

        if device.credential_ref:
            try:
                await self.vault_client.delete_credentials(device.credential_ref)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Failed to delete credentials from OpenBao for device %d: %s", device_id, exc)

        await session.delete(device)
        await session.commit()
        logger.info("Deleted device asset ID %d", device_id)
        return True

    async def test_connection(self, session: AsyncSession, device_id: int) -> dict[str, Any]:
        """Test reachability and SSH authentication of device asset, updating its status."""
        device = await self.get_device(session, device_id)
        if not device:
            raise DeviceNotFoundError(f"Device asset {device_id} not found")

        is_alive = False
        error_msg = None
        latency_ms = 0.0

        try:
            creds = await self.vault_client.read_credentials(device.credential_ref)
            adapter = self.gateway.create_adapter(device, credentials=creds, timeout=10.0)
            start_t = time.perf_counter()
            async with adapter:
                is_alive = await adapter.check_alive()
            latency_ms = round((time.perf_counter() - start_t) * 1000, 1)
        except Exception as exc:  # noqa: BLE001
            error_msg = str(exc)
            logger.warning("Connection test failed for device %s: %s", device.name, exc)

        device.status = "online" if is_alive else "unreachable"
        await session.commit()
        await session.refresh(device)

        return {
            "device_id": device.id,
            "status": device.status,
            "is_alive": is_alive,
            "success": is_alive,
            "latency_ms": latency_ms,
            "message": "握手正常" if is_alive else (error_msg or "设备无法连通"),
            "error": error_msg,
        }

    async def execute_command(
        self,
        session: AsyncSession,
        device_id: int,
        command: str,
        operator: str = "admin",
        trace_id: str | None = None,
        timeout: float | None = None,
    ) -> ExecutionResult:
        """Retrieve credentials JIT, evaluate security rules, execute command via gateway, and log audit trail."""
        device = await self.get_device(session, device_id)
        if not device:
            raise DeviceNotFoundError(f"Device asset {device_id} not found")

        # 1. Fetch credentials into transient stack memory
        creds = await self.vault_client.read_credentials(device.credential_ref)

        # 2. Execute via Gateway (includes RuleEngine evaluation)
        try:
            result = await self.gateway.execute(
                device=device,
                cmd=command,
                credentials=creds,
                run_id=trace_id,
                timeout=timeout,
            )

            matched_rule = result.extra.get("matched_rule_id") if result.extra else None
            snippet = (
                result.stdout[:200]
                if result.stdout
                else (result.stderr[:200] if result.stderr else None)
            )

            await self.audit_service.record_audit_event(
                session=session,
                operator=operator,
                command=command,
                judgment_action="ALLOW",
                device_id=device_id,
                trace_id=trace_id,
                matched_rule_id=matched_rule,
                exit_code=result.exit_code,
                duration_ms=int(result.duration_ms),
                log_file_path=result.raw_log_path,
                output_snippet=snippet,
            )
            return result

        except SecurityBlockError as exc:
            verdict = exc.verdict
            await self.audit_service.record_audit_event(
                session=session,
                operator=operator,
                command=command,
                judgment_action="BLOCK",
                device_id=device_id,
                trace_id=trace_id,
                matched_rule_id=verdict.matched_rule_id,
                exit_code=-1,
                duration_ms=0,
                output_snippet=f"BLOCKED: {verdict.reason}",
            )
            await session.commit()
            raise

        except ApprovalRequiredError as exc:
            verdict = exc.verdict
            await self.audit_service.record_audit_event(
                session=session,
                operator=operator,
                command=command,
                judgment_action="REQUIRE_APPROVAL",
                device_id=device_id,
                trace_id=trace_id,
                matched_rule_id=verdict.matched_rule_id,
                exit_code=None,
                duration_ms=0,
                output_snippet=f"APPROVAL_REQUIRED: Ticket {exc.ticket_id}",
            )
            await session.commit()
            raise
