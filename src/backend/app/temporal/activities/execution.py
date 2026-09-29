"""Temporal Activity: CommandGateway execution with output teeing."""

from __future__ import annotations

import logging
from typing import Any

from temporalio import activity

from app.adapters.base import DeviceAdapterError
from app.adapters.gateway import DeviceAdapterGateway
from app.db.session import AsyncSessionLocal
from app.models.device import DeviceAsset
from app.services.vault import get_vault_client
from app.temporal.schemas import (
    ExecuteCommandsActivityInput,
    ExecuteCommandsActivityResult,
)

logger = logging.getLogger(__name__)


@activity.defn(name="execute_device_commands")
async def execute_device_commands(
    params: ExecuteCommandsActivityInput,
) -> ExecuteCommandsActivityResult:
    """Execute change commands sequentially on target device via CommandGateway."""
    logger.info(
        "Executing %d command(s) for trace_id=%s on device_id=%d",
        len(params.commands),
        params.trace_id,
        params.device_id,
    )

    async with AsyncSessionLocal() as session:
        device = await session.get(DeviceAsset, params.device_id)
        if not device:
            err = f"Device ID {params.device_id} not found"
            logger.error(err)
            return ExecuteCommandsActivityResult(
                success=False,
                step_outputs=[],
                failed_step=0,
                error=err,
            )

        creds = None
        if device.credential_ref:
            try:
                vault_client = get_vault_client()
                creds = await vault_client.read_credentials(device.credential_ref)
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "Failed to fetch credentials for device %s from vault: %s",
                    device.name,
                    exc,
                )

    gateway = DeviceAdapterGateway()
    step_outputs: list[dict[str, Any]] = []

    for idx, cmd in enumerate(params.commands):
        logger.info("Executing step %d: '%s' on %s", idx, cmd, device.name)
        try:
            result = await gateway.execute(
                device=device,
                cmd=cmd,
                credentials=creds,
                run_id=params.trace_id,
                step_index=idx,
            )

            output_entry = {
                "step": idx,
                "command": cmd,
                "exit_code": result.exit_code,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "duration_ms": result.duration_ms,
                "log_path": result.raw_log_path,
            }
            step_outputs.append(output_entry)

            if result.exit_code != 0:
                err_msg = (
                    f"Command '{cmd}' (step {idx}) failed with exit code {result.exit_code}: "
                    f"{result.stderr or result.stdout}"
                )
                logger.warning(err_msg)
                return ExecuteCommandsActivityResult(
                    success=False,
                    step_outputs=step_outputs,
                    failed_step=idx,
                    error=err_msg,
                )

        except (DeviceAdapterError, OSError, RuntimeError, TimeoutError) as exc:
            err_msg = f"Step {idx} execution failed with error: {exc}"
            logger.error(err_msg)
            return ExecuteCommandsActivityResult(
                success=False,
                step_outputs=step_outputs,
                failed_step=idx,
                error=err_msg,
            )
        except Exception as exc:  # noqa: BLE001
            err_msg = f"Unexpected error executing step {idx}: {exc}"
            logger.error(err_msg)
            return ExecuteCommandsActivityResult(
                success=False,
                step_outputs=step_outputs,
                failed_step=idx,
                error=err_msg,
            )

    return ExecuteCommandsActivityResult(
        success=True,
        step_outputs=step_outputs,
        failed_step=None,
        error=None,
    )
