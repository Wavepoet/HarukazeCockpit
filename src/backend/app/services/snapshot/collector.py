"""Snapshot Collector Service: Collects, hashes, and persists device baseline snapshots."""

from __future__ import annotations

import enum
import hashlib
import logging
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import anyio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.base import DeviceAdapterError
from app.adapters.gateway import DeviceAdapterGateway
from app.models.device import DeviceAsset
from app.models.inspection import DeviceSnapshot, InspectionProfile

logger = logging.getLogger(__name__)


class SnapshotStatus(str, enum.Enum):
    """Execution status of a snapshot collection pass."""

    COLLECTED = "COLLECTED"
    SKIPPED = "SKIPPED"
    FAILED = "FAILED"


class SnapshotPhase(str, enum.Enum):
    """Workflow phase during which snapshot is taken."""

    PRE_CHECK = "PRE_CHECK"
    POST_CHECK = "POST_CHECK"


@dataclass
class SingleCommandSnapshot:
    """Snapshot output and metadata for a single command."""

    command: str
    exit_code: int
    sha256_hash: str
    file_path: str
    duration_ms: float
    stdout_snippet: str
    status: str = "SUCCESS"


@dataclass
class SnapshotExecutionResult:
    """Comprehensive result of a device snapshot collection execution."""

    status: SnapshotStatus
    device_id: int
    trace_id: str
    phase: str
    profile_name: str | None
    message: str
    snapshots: list[SingleCommandSnapshot] = field(default_factory=list)


def find_project_snapshot_root() -> Path:
    """Locate the persistent `data/snapshots` directory across environments."""
    env_dir = os.environ.get("HZ_DATA_SNAPSHOT_DIR")
    if env_dir:
        p = Path(env_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

    current = Path(__file__).resolve().parent
    for parent in [current, *current.parents]:
        data_snapshots = parent / "data" / "snapshots"
        if data_snapshots.is_dir() or (parent / "data").is_dir():
            data_snapshots.mkdir(parents=True, exist_ok=True)
            return data_snapshots

    fallback = Path.cwd() / "data" / "snapshots"
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


def _write_snapshot_file(path_str: str, content: str) -> None:
    """Write snapshot content synchronously to disk."""
    p = Path(path_str)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", errors="replace") as f:
        f.write(content)


def slugify_command(cmd: str) -> str:
    """Generate a filesystem-safe slug from a command string."""
    clean = re.sub(r"[^\w\.-]", "_", cmd.strip().lower())
    clean = re.sub(r"_+", "_", clean).strip("_")
    return clean[:48] or "command"


from app.services.snapshot.template_manager import (
    CollectorTemplateManager,
    default_template_manager,
)


class SnapshotCollectorService:
    """Service orchestrating device state baseline collection and skip-on-blank enforcement."""

    def __init__(
        self,
        session: AsyncSession | None = None,
        gateway: DeviceAdapterGateway | None = None,
        base_snapshot_dir: Path | str | None = None,
        template_manager: CollectorTemplateManager | None = None,
    ) -> None:
        self.session = session
        self.gateway = gateway or DeviceAdapterGateway()
        self.base_snapshot_dir = (
            Path(base_snapshot_dir) if base_snapshot_dir else find_project_snapshot_root()
        )
        self.base_snapshot_dir.mkdir(parents=True, exist_ok=True)
        self.template_manager = template_manager or default_template_manager

    def resolve_snapshot_path(
        self,
        device_id: int | str,
        trace_id: str,
        phase: str,
        command_slug: str,
    ) -> str:
        """Construct deterministic file path: data/snapshots/{device_id}/{trace_id}_{phase}_{slug}.cfg."""
        clean_dev = re.sub(r"[^\w\.-]", "_", str(device_id)).strip(".") or "device"
        clean_trace = re.sub(r"[^\w\.-]", "_", str(trace_id)).strip(".") or "trace"
        clean_phase = phase.lower()
        dev_dir = self.base_snapshot_dir / clean_dev
        dev_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{clean_trace}_{clean_phase}_{command_slug}.cfg"
        return str(dev_dir / filename)

    async def resolve_inspection_commands(
        self, device: DeviceAsset
    ) -> tuple[str | None, list[dict[str, Any]] | None]:
        """Resolve inspection profile name and command list from file templates or DB.

        Returns:
            (profile_name, commands) if configured, or (None, None) if unconfigured (blank).
        """
        # 1. Check extra_metadata["collector_template"]
        tpl_name: str | None = None
        if device.extra_metadata and isinstance(device.extra_metadata, dict):
            raw_tpl = device.extra_metadata.get("collector_template")
            if raw_tpl and str(raw_tpl).strip():
                tpl_name = str(raw_tpl).strip()

        # 2. Check relationship or foreign key if not set in extra_metadata
        if not tpl_name:
            if device.inspection_profile is not None:
                tpl_name = device.inspection_profile.name
            elif device.inspection_profile_id and self.session is not None:
                stmt = select(InspectionProfile).where(
                    InspectionProfile.id == device.inspection_profile_id
                )
                result = await self.session.execute(stmt)
                db_prof = result.scalar_one_or_none()
                if db_prof:
                    tpl_name = db_prof.name

        # If still no template identifier, it's blank!
        if not tpl_name:
            if device.inspection_profile is not None and device.inspection_profile.commands:
                return device.inspection_profile.name, device.inspection_profile.commands
            return None, None

        # 3. Resolve from file-driven CollectorTemplateManager
        file_tpl = self.template_manager.get_template(tpl_name)
        if file_tpl is not None:
            cmd_dicts = [
                {
                    "command": c.command,
                    "timeout_sec": c.timeout_sec,
                    "is_critical": c.is_critical,
                    "description": c.description,
                }
                for c in file_tpl.commands
            ]
            return file_tpl.name, cmd_dicts

        # 4. Fallback to DB InspectionProfile if file not found
        if device.inspection_profile is not None:
            return device.inspection_profile.name, device.inspection_profile.commands or []

        if device.inspection_profile_id and self.session is not None:
            stmt = select(InspectionProfile).where(
                InspectionProfile.id == device.inspection_profile_id
            )
            result = await self.session.execute(stmt)
            db_prof = result.scalar_one_or_none()
            if db_prof:
                return db_prof.name, db_prof.commands or []

        # Target template was named but could not be found anywhere
        return tpl_name, None

    async def resolve_profile(self, device: DeviceAsset) -> InspectionProfile | None:
        """Resolve the InspectionProfile bound to the device, if any (deprecated)."""
        if device.inspection_profile is not None:
            return device.inspection_profile

        if not device.inspection_profile_id:
            return None

        if self.session is not None:
            stmt = select(InspectionProfile).where(
                InspectionProfile.id == device.inspection_profile_id
            )
            result = await self.session.execute(stmt)
            return result.scalar_one_or_none()

        return None

    async def collect(
        self,
        device: DeviceAsset,
        trace_id: str,
        phase: str = SnapshotPhase.PRE_CHECK.value,
        credentials: dict[str, Any] | None = None,
    ) -> SnapshotExecutionResult:
        """Collect state snapshot for target device.

        CRITICAL SAFEGUARD: If no collector template or inspection profile is configured,
        this method strictly SKIPS collection without issuing any remote commands.
        """
        # Step 1: Skip-on-blank evaluation
        profile_name, commands = await self.resolve_inspection_commands(device)

        if profile_name is None and commands is None:
            logger.info(
                "Device '%s' (id=%s) has no inspection profile configured. Skipping snapshot collection.",
                device.name,
                device.id,
            )
            return SnapshotExecutionResult(
                status=SnapshotStatus.SKIPPED,
                device_id=device.id,
                trace_id=trace_id,
                phase=phase,
                profile_name=None,
                message="Device has no inspection profile configured; snapshot collection skipped safely.",
            )

        if commands is None:
            err_msg = (
                f"Referenced collector template '{profile_name}' not found on disk or database for device '{device.name}'."
            )
            logger.error(err_msg)
            return SnapshotExecutionResult(
                status=SnapshotStatus.FAILED,
                device_id=device.id,
                trace_id=trace_id,
                phase=phase,
                profile_name=profile_name,
                message=err_msg,
            )

        # Step 2: Execute commands defined in template/profile
        snapshots: list[SingleCommandSnapshot] = []

        for item in commands:
            cmd = item.get("command") if isinstance(item, dict) else str(item)
            if not cmd:
                continue

            timeout_sec = float(item.get("timeout_sec", 30.0)) if isinstance(item, dict) else 30.0
            is_critical = bool(item.get("is_critical", False)) if isinstance(item, dict) else False
            slug = slugify_command(cmd)

            file_path = self.resolve_snapshot_path(
                device_id=device.id,
                trace_id=trace_id,
                phase=phase,
                command_slug=slug,
            )

            try:
                exec_result = await self.gateway.execute(
                    device=device,
                    cmd=cmd,
                    credentials=credentials,
                    run_id=f"{trace_id}_{phase.lower()}",
                    timeout=timeout_sec,
                )
                output_content = exec_result.stdout or ""
                sha256 = hashlib.sha256(output_content.encode("utf-8")).hexdigest()

                # Physical file write
                await anyio.to_thread.run_sync(_write_snapshot_file, file_path, output_content)

                cmd_snap = SingleCommandSnapshot(
                    command=cmd,
                    exit_code=exec_result.exit_code,
                    sha256_hash=sha256,
                    file_path=file_path,
                    duration_ms=exec_result.duration_ms,
                    stdout_snippet=output_content[:200],
                    status=exec_result.status.value,
                )
                snapshots.append(cmd_snap)

                # Persist DB entry if session exists
                if self.session is not None:
                    db_snap = DeviceSnapshot(
                        trace_id=trace_id,
                        device_id=device.id,
                        phase=phase,
                        profile_name=profile_name,
                        command=cmd,
                        sha256_hash=sha256,
                        file_path=file_path,
                        structured_data=exec_result.structured_data,
                    )
                    self.session.add(db_snap)

                if is_critical and exec_result.exit_code != 0:
                    logger.warning(
                        "Critical inspection command '%s' failed on device '%s' (exit code %s)",
                        cmd,
                        device.name,
                        exec_result.exit_code,
                    )

            except (DeviceAdapterError, OSError, RuntimeError, ValueError, TimeoutError) as e:
                logger.error("Failed executing inspection command '%s' on %s: %s", cmd, device.name, e)
                if is_critical:
                    return SnapshotExecutionResult(
                        status=SnapshotStatus.FAILED,
                        device_id=device.id,
                        trace_id=trace_id,
                        phase=phase,
                        profile_name=profile_name,
                        message=f"Critical inspection command '{cmd}' failed: {e}",
                        snapshots=snapshots,
                    )

        if self.session is not None:
            await self.session.flush()

        return SnapshotExecutionResult(
            status=SnapshotStatus.COLLECTED,
            device_id=device.id,
            trace_id=trace_id,
            phase=phase,
            profile_name=profile_name,
            message=f"Successfully collected {len(snapshots)} snapshot item(s) using profile '{profile_name}'.",
            snapshots=snapshots,
        )
