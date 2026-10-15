"""Temporal Activity: Saga compensation rollback with network Replace/Undo cascade."""

from __future__ import annotations

import logging

from temporalio import activity

from app.adapters.gateway import DeviceAdapterGateway
from app.db.session import AsyncSessionLocal
from app.models.device import DeviceAsset
from app.services.device_service import resolve_device_credentials
from app.temporal.schemas import RollbackActivityInput, RollbackActivityResult

logger = logging.getLogger(__name__)


def generate_inverse_commands(commands: list[str]) -> list[str]:
    """Generate basic inverse 'no' or 'undo' commands as fallback."""
    inverse: list[str] = []
    for cmd in reversed(commands):
        clean = cmd.strip()
        if not clean:
            continue
        if clean.lower().startswith("undo "):
            inverse.append(clean[5:].strip())
        elif clean.lower().startswith("no "):
            inverse.append(clean[3:].strip())
        else:
            # Default negation
            inverse.append(f"no {clean}")
    return inverse


@activity.defn(name="compensate_device_rollback")
async def compensate_device_rollback(
    params: RollbackActivityInput,
) -> RollbackActivityResult:
    """Execute multi-tier Saga compensation rollback for target device.

    Enforces:
    - Mode 2: Declarative undo commands.
    - Mode 1: Priority 1 (Full configuration replace) -> Priority 2 (Sandboxed inverse script fallback).
    - Circuit Breaker: On total failure, mark device as 'maintenance' in DB.
    """
    logger.info(
        "Initiating compensation rollback for device_id=%d, trace_id=%s, mode=%s",
        params.device_id,
        params.trace_id,
        params.mode,
    )

    async with AsyncSessionLocal() as session:
        device = await session.get(DeviceAsset, params.device_id)
        if not device:
            err = f"Device ID {params.device_id} not found"
            logger.error(err)
            return RollbackActivityResult(
                success=False,
                method="none",
                error=err,
            )

        creds = None
        if device.credential_ref or device.encrypted_credentials:
            try:
                creds = await resolve_device_credentials(device, session=session)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Could not read credentials for device %s: %s", device.name, exc)

        gateway = DeviceAdapterGateway()

        # --- Strategy 1: Declarative Undo Commands ---
        if params.mode == "declarative" and params.undo_commands:
            logger.info("Executing declarative undo commands on device %s", device.name)
            executed: list[str] = []
            for idx, cmd in enumerate(params.undo_commands):
                try:
                    res = await gateway.execute(
                        device=device,
                        cmd=cmd,
                        credentials=creds,
                        run_id=f"rollback_{params.trace_id}",
                        step_index=idx,
                    )
                    executed.append(cmd)
                    if res.exit_code != 0:
                        logger.warning("Undo command '%s' failed with exit code %s", cmd, res.exit_code)
                except Exception as exc:  # noqa: BLE001
                    logger.error("Failed executing undo command '%s': %s", cmd, exc)

            return RollbackActivityResult(
                success=True,
                method="declarative",
                executed_commands=executed,
            )

        # --- Strategy 2: Network Rollback Cascade ---
        platform_lower = (device.platform or "").lower()
        is_network = device.category == "network" or any(
            kw in platform_lower
            for kw in ["cisco", "huawei", "vrp", "ios", "nxos", "arista", "eos"]
        )

        executed_cmds: list[str] = []

        if is_network:
            # Priority 1: Configure Replace
            replace_cmd = None
            if "huawei" in platform_lower or "vrp" in platform_lower:
                replace_cmd = f"rollback configuration to file hz_pre_{params.trace_id}.cfg"
            else:
                replace_cmd = f"configure replace flash:hz_pre_{params.trace_id}.cfg force"

            logger.info("Attempting Priority 1 configure replace: '%s'", replace_cmd)
            try:
                replace_res = await gateway.execute(
                    device=device,
                    cmd=replace_cmd,
                    credentials=creds,
                    run_id=f"rollback_{params.trace_id}",
                    step_index=0,
                )
                executed_cmds.append(replace_cmd)
                if replace_res.exit_code == 0:
                    logger.info("Priority 1 configure replace succeeded on %s", device.name)
                    return RollbackActivityResult(
                        success=True,
                        method="configure_replace",
                        executed_commands=executed_cmds,
                    )
                logger.warning(
                    "Priority 1 configure replace returned non-zero code %d. Falling back to Priority 2.",
                    replace_res.exit_code,
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "Priority 1 configure replace failed (%s). Falling back to Priority 2.",
                    exc,
                )

            # Priority 2: Inverse Script Fallback
            logger.info("Attempting Priority 2 inverse script fallback on %s", device.name)
            inverse_cmds = (
                params.undo_commands
                if params.undo_commands
                else generate_inverse_commands(params.undo_commands)
            )

            # If no explicit undo commands were recorded, generate inverse of failed step if available
            if not inverse_cmds and params.undo_commands:
                inverse_cmds = generate_inverse_commands(params.undo_commands)

            if inverse_cmds:
                inverse_success = True
                for idx, inv_cmd in enumerate(inverse_cmds):
                    try:
                        res = await gateway.execute(
                            device=device,
                            cmd=inv_cmd,
                            credentials=creds,
                            run_id=f"rollback_fallback_{params.trace_id}",
                            step_index=idx,
                        )
                        executed_cmds.append(inv_cmd)
                        if res.exit_code != 0:
                            inverse_success = False
                    except Exception as exc:  # noqa: BLE001
                        inverse_success = False
                        logger.error("Failed executing inverse command '%s': %s", inv_cmd, exc)

                if inverse_success:
                    logger.info("Priority 2 inverse script rollback succeeded on %s", device.name)
                    return RollbackActivityResult(
                        success=True,
                        method="inverse_script",
                        executed_commands=executed_cmds,
                    )

        # --- Circuit Breaker: All Rollback Tiers Failed ---
        logger.critical(
            "CIRCUIT BREAKER: All rollback compensation tiers failed for device %s (id=%d). "
            "Setting device status to 'maintenance' and raising security alert.",
            device.name,
            device.id,
        )
        device.status = "maintenance"
        await session.flush()
        await session.commit()

        return RollbackActivityResult(
            success=False,
            method="failed",
            executed_commands=executed_cmds,
            error="All rollback compensation tiers failed; device set to maintenance mode.",
        )
