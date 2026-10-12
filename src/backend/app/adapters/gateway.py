"""Device Adapter Gateway: Protocol dispatch, credential binding, and raw session audit logging."""

from __future__ import annotations

import os
import re
import time
import uuid
from pathlib import Path
from typing import Any, ClassVar

import anyio

from app.adapters.base import (
    BaseDeviceAdapter,
    DeviceAdapterError,
    ExecutionResult,
    ExecutionStatus,
)
from app.adapters.linux import LinuxSSHAdapter
from app.adapters.netconf import NetconfAdapter
from app.adapters.network import NetworkSSHAdapter
from app.adapters.restconf import RestconfAdapter
from app.adapters.snmp import SnmpAdapter
from app.adapters.telnet import TelnetAdapter
from app.adapters.vendor_rest import VendorRestAdapter
from app.rules.engine import RuleEngine
from app.rules.models import ApprovalRequiredError, SecurityBlockError


def _append_session_log(log_path: str, message: str) -> None:
    """Synchronously append a security interception line to the raw session log."""
    Path(log_path).parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(message)


def find_project_log_root() -> Path:
    """Locate the persistent `data/logs` directory across development and production environments."""
    # Check environment variable first
    env_dir = os.environ.get("HZ_DATA_LOG_DIR")
    if env_dir:
        p = Path(env_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

    # Traverse upward from current module to find workspace root with data/logs
    current = Path(__file__).resolve().parent
    for parent in [current, *current.parents]:
        data_logs = parent / "data" / "logs"
        if data_logs.is_dir() or (parent / "data").is_dir():
            data_logs.mkdir(parents=True, exist_ok=True)
            return data_logs

    # Fallback to local data/logs
    fallback = Path.cwd() / "data" / "logs"
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


class DeviceAdapterGateway:
    """Gateway orchestrating device protocol dispatch and session lifecycle.

    Dispatches commands to `LinuxSSHAdapter` or `NetworkSSHAdapter` according to device asset platform
    and streams raw interaction logs into `data/logs/{device_id}/{run_id}.log`.
    """

    NETWORK_PLATFORMS: ClassVar[set[str]] = {
        "cisco",
        "cisco_ios",
        "cisco_nxos",
        "ios",
        "nxos",
        "huawei",
        "huawei_vrp",
        "vrp",
        "h3c",
        "comware",
        "arista",
        "eos",
        "junos",
        "juniper",
        "switch",
        "router",
        "firewall",
    }

    SERVER_PLATFORMS: ClassVar[set[str]] = {
        "linux",
        "ubuntu",
        "debian",
        "centos",
        "rhel",
        "openeuler",
        "rocky",
        "alma",
        "server",
        "host",
    }

    def __init__(
        self,
        base_log_dir: str | Path | None = None,
        rule_engine: RuleEngine | None = None,
    ):
        self.base_log_dir = Path(base_log_dir) if base_log_dir else find_project_log_root()
        self.base_log_dir.mkdir(parents=True, exist_ok=True)
        self.rule_engine = rule_engine

    def resolve_adapter_class(
        self,
        platform: str,
        category: str = "",
        protocol: str = "ssh",
    ) -> type[BaseDeviceAdapter]:
        """Determine whether an asset requires Linux exec, Network PTY, RESTCONF, NETCONF, or SNMP adapter."""
        proto = (protocol or "ssh").lower()
        if proto == "netconf":
            return NetconfAdapter
        elif proto == "restconf":
            return RestconfAdapter
        elif proto == "vendor_api":
            return VendorRestAdapter
        elif proto == "telnet":
            return TelnetAdapter
        elif proto == "snmp":
            return SnmpAdapter

        plat_lower = (platform or "").lower()
        cat_lower = (category or "").lower()

        if cat_lower == "network" or any(kw in plat_lower for kw in self.NETWORK_PLATFORMS):
            return NetworkSSHAdapter
        return LinuxSSHAdapter

    def resolve_vendor_dialect(self, platform: str) -> str:
        """Map asset platform string to vendor dialect name."""
        plat = platform.lower()
        if "cisco" in plat or "ios" in plat or "nxos" in plat:
            return "cisco"
        elif "huawei" in plat or "vrp" in plat:
            return "huawei"
        elif "h3c" in plat or "comware" in plat:
            return "h3c"
        elif "arista" in plat or "eos" in plat:
            return "arista"
        elif "junos" in plat or "juniper" in plat:
            return "junos"
        return "generic"

    def resolve_log_path(self, device_id: int | str, run_id: str | None = None) -> str:
        """Construct the persistent file path for raw session logs under data/logs/{device_id}/{run_id}.log."""
        clean_dev = re.sub(r"[^\w\.-]", "_", str(device_id)).strip(".") or "device"
        clean_run = (
            re.sub(r"[^\w\.-]", "_", str(run_id)).strip(".")
            if run_id
            else f"run_{int(time.time() * 1000)}_{uuid.uuid4().hex[:8]}"
        )
        device_dir = self.base_log_dir / clean_dev
        device_dir.mkdir(parents=True, exist_ok=True)
        return str(device_dir / f"{clean_run}.log")

    def create_adapter(
        self,
        device: Any,
        credentials: dict[str, Any] | None = None,
        timeout: float = 30.0,
        **kwargs: Any,
    ) -> BaseDeviceAdapter:
        """Instantiate appropriate adapter instance for the specified device and credentials."""
        creds = credentials or {}

        # Extract device fields whether DeviceAsset instance or dictionary
        device_id = (
            getattr(device, "id", None) if not isinstance(device, dict) else device.get("id")
        )
        host = (
            getattr(device, "ip_address", None)
            if not isinstance(device, dict)
            else device.get("ip_address")
        )
        port = (
            getattr(device, "port", 22) if not isinstance(device, dict) else device.get("port", 22)
        )
        platform = (
            getattr(device, "platform", "linux")
            if not isinstance(device, dict)
            else device.get("platform", "linux")
        )
        category = (
            getattr(device, "category", "server")
            if not isinstance(device, dict)
            else device.get("category", "server")
        )
        protocol = (
            getattr(device, "protocol", "ssh")
            if not isinstance(device, dict)
            else device.get("protocol", "ssh")
        )
        extra_metadata = (
            getattr(device, "extra_metadata", {})
            if not isinstance(device, dict)
            else device.get("extra_metadata", {})
        ) or {}
        protocol_options = extra_metadata.get("protocol_options", {})

        if not host:
            raise DeviceAdapterError(f"Missing management IP address for device: {device}")

        adapter_cls = self.resolve_adapter_class(platform, category, protocol)

        # Credentials extraction
        username = creds.get("username")
        if not username:
            username = "admin" if adapter_cls is NetworkSSHAdapter else "root"
        password = creds.get("password")
        private_key = creds.get("private_key")
        enable_password = creds.get("enable_password") or creds.get("secret")
        token = creds.get("token")
        api_key = creds.get("api_key")
        community = creds.get("community")

        adapter_kwargs: dict[str, Any] = {
            "host": host,
            "port": port or 22,
            "username": username,
            "password": password,
            "private_key": private_key,
            "timeout": timeout,
            "device_id": str(device_id) if device_id else None,
            "protocol_options": protocol_options,
            "token": token,
            "api_key": api_key,
            "community": community,
            "enable_password": enable_password,
            **kwargs,
        }

        if adapter_cls is NetworkSSHAdapter:
            vendor = self.resolve_vendor_dialect(platform)
            adapter_kwargs["vendor"] = vendor

        return adapter_cls(**adapter_kwargs)

    async def execute(
        self,
        device: Any,
        cmd: str,
        credentials: dict[str, Any] | None = None,
        run_id: str | None = None,
        timeout: float | None = None,
        **kwargs: Any,
    ) -> ExecutionResult:
        """Dispatch a single command to the target device, enforcing pre-execution security interception."""
        device_id = (
            getattr(device, "id", "generic")
            if not isinstance(device, dict)
            else device.get("id", "generic")
        )
        log_path = self.resolve_log_path(device_id, run_id)

        # Pre-execution security rule evaluation
        matched_rule_id = None
        if self.rule_engine is not None:
            verdict = self.rule_engine.evaluate_command(cmd, device=device)
            matched_rule_id = verdict.matched_rule_id

            if verdict.is_blocked:
                msg = f"\n[SECURITY INTERCEPT - BLOCK] Rule: {verdict.matched_rule_id} Reason: {verdict.reason}\n"
                await anyio.to_thread.run_sync(_append_session_log, log_path, msg)
                raise SecurityBlockError(verdict)

            elif verdict.requires_approval:
                ticket_id = f"APPR_{uuid.uuid4().hex[:12]}"
                verdict_with_ticket = verdict.model_copy(update={"ticket_id": ticket_id})
                msg = f"\n[SECURITY INTERCEPT - APPROVAL REQUIRED] Ticket: {ticket_id} Rule: {verdict.matched_rule_id} Reason: {verdict.reason}\n"
                await anyio.to_thread.run_sync(_append_session_log, log_path, msg)
                raise ApprovalRequiredError(verdict_with_ticket, ticket_id=ticket_id)

        adapter = self.create_adapter(
            device, credentials=credentials, timeout=timeout or 30.0, **kwargs
        )
        async with adapter:
            result = await adapter.execute_command(
                cmd,
                timeout=timeout,
                raw_log_path=log_path,
            )
            extra_meta = dict(result.extra) if hasattr(result, "extra") and result.extra else {}
            if matched_rule_id:
                extra_meta["matched_rule_id"] = matched_rule_id

            return ExecutionResult(
                status=result.status,
                stdout=result.stdout,
                stderr=result.stderr,
                exit_code=result.exit_code,
                duration_ms=result.duration_ms,
                structured_data=result.structured_data,
                raw_log_path=result.raw_log_path or log_path,
                extra=extra_meta,
            )

    execute_command = execute

    async def run_pipeline(
        self,
        device: Any,
        python_code: str,
        credentials: dict[str, Any] | None = None,
        run_id: str | None = None,
        timeout: float | None = None,
        **kwargs: Any,
    ) -> ExecutionResult:
        """Execute a zero-disk Python memory pipeline on a Linux server asset."""
        device_id = (
            getattr(device, "id", "generic")
            if not isinstance(device, dict)
            else device.get("id", "generic")
        )
        platform = (
            getattr(device, "platform", "linux")
            if not isinstance(device, dict)
            else device.get("platform", "linux")
        )
        category = (
            getattr(device, "category", "server")
            if not isinstance(device, dict)
            else device.get("category", "server")
        )

        adapter_cls = self.resolve_adapter_class(platform, category)
        if adapter_cls is not LinuxSSHAdapter:
            return ExecutionResult(
                status=ExecutionStatus.FAILED,
                stdout="",
                stderr=f"Python pipeline is not supported on network platform: {platform}",
                exit_code=-1,
                duration_ms=0.0,
                structured_data=None,
                raw_log_path=None,
            )

        log_path = self.resolve_log_path(device_id, run_id)
        adapter: LinuxSSHAdapter = self.create_adapter(
            device, credentials=credentials, timeout=timeout or 30.0, **kwargs
        )  # type: ignore

        async with adapter:
            result = await adapter.run_python_pipeline(
                python_code=python_code,
                timeout=timeout,
                raw_log_path=log_path,
            )
            if not result.raw_log_path:
                result = ExecutionResult(
                    status=result.status,
                    stdout=result.stdout,
                    stderr=result.stderr,
                    exit_code=result.exit_code,
                    duration_ms=result.duration_ms,
                    structured_data=result.structured_data,
                    raw_log_path=log_path,
                )
            return result
