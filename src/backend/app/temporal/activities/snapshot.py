"""Temporal Activity: Device state snapshot collection with skip-on-blank enforcement."""

from __future__ import annotations

import hashlib
import logging

from temporalio import activity

from app.db.session import AsyncSessionLocal
from app.models.device import DeviceAsset
from app.services.device_service import resolve_device_credentials
from app.services.snapshot.collector import SnapshotCollectorService, SnapshotStatus
from app.temporal.schemas import SnapshotActivityInput, SnapshotActivityResult

logger = logging.getLogger(__name__)


@activity.defn(name="collect_device_snapshot")
async def collect_device_snapshot(params: SnapshotActivityInput) -> SnapshotActivityResult:
    """Collect device baseline snapshot before/after changes.

    Enforces skip-on-blank: if device has no inspection profile configured,
    returns SKIPPED without issuing remote commands.
    """
    logger.info(
        "Executing collect_device_snapshot for device_id=%d, trace_id=%s, phase=%s",
        params.device_id,
        params.trace_id,
        params.phase,
    )

    async with AsyncSessionLocal() as session:
        # 1. Fetch target device
        device = await session.get(DeviceAsset, params.device_id)
        if not device:
            err = f"Device ID {params.device_id} not found"
            logger.error(err)
            return SnapshotActivityResult(status="ERROR", error=err)

        # 2. Check skip-on-blank
        if not device.inspection_profile_id:
            logger.info(
                "Device '%s' (id=%d) has no inspection profile. Skipping snapshot collection.",
                device.name,
                device.id,
            )
            return SnapshotActivityResult(
                status="SKIPPED",
                config_hash=None,
                file_path=None,
            )

        # 3. Read credentials from Vault / DB fallback
        creds = None
        if device.credential_ref or device.encrypted_credentials:
            try:
                creds = await resolve_device_credentials(device, session=session)
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "Could not load credentials for device %s: %s",
                    device.name,
                    exc,
                )

        # 4. Invoke collector service
        try:
            collector = SnapshotCollectorService(session=session)
            exec_res = await collector.collect(
                device=device,
                trace_id=params.trace_id,
                phase=params.phase,
                credentials=creds,
            )

            if exec_res.status == SnapshotStatus.SKIPPED:
                return SnapshotActivityResult(status="SKIPPED", config_hash=None, file_path=None)

            if exec_res.status == SnapshotStatus.FAILED:
                return SnapshotActivityResult(
                    status="ERROR",
                    error=exec_res.message,
                )

            # Compute composite hash if multiple items
            composite_hash = None
            primary_path = None
            if exec_res.snapshots:
                primary_path = exec_res.snapshots[0].file_path
                if len(exec_res.snapshots) == 1:
                    composite_hash = exec_res.snapshots[0].sha256_hash
                else:
                    combined = "".join(s.sha256_hash for s in exec_res.snapshots)
                    composite_hash = hashlib.sha256(combined.encode("utf-8")).hexdigest()

            await session.commit()
            return SnapshotActivityResult(
                status="COLLECTED",
                config_hash=composite_hash,
                file_path=primary_path,
            )

        except Exception as exc:  # noqa: BLE001
            await session.rollback()
            logger.error("Snapshot activity failed with unexpected error: %s", exc)
            return SnapshotActivityResult(
                status="ERROR",
                error=str(exc),
            )
