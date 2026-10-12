"""Vendor REST/JSON-RPC adapter: Arista eAPI and Cisco NX-API execution engine."""

from __future__ import annotations

import json
import logging
import time
from typing import Any

import httpx

from app.adapters.base import (
    BaseDeviceAdapter,
    DeviceAuthError,
    DeviceConnectionError,
    DeviceTimeoutError,
    ExecutionResult,
    ExecutionStatus,
)

logger = logging.getLogger(__name__)


class VendorRestAdapter(BaseDeviceAdapter):
    """Adapter for data center switches supporting JSON-RPC / REST APIs (Arista eAPI, Cisco NX-API)."""

    def __init__(
        self,
        host: str,
        port: int = 443,
        username: str = "",
        password: str | None = None,
        private_key: str | None = None,
        timeout: float = 30.0,
        device_id: str | None = None,
        **kwargs: Any,
    ):
        super().__init__(
            host=host,
            port=port,
            username=username,
            password=password,
            private_key=private_key,
            timeout=timeout,
            device_id=device_id,
            **kwargs,
        )
        protocol_options = self.extra_params.get("protocol_options") or {}

        self.transport = protocol_options.get("transport", self.extra_params.get("transport", "https"))
        self.tls_verify = bool(protocol_options.get("tls_verify", self.extra_params.get("tls_verify", False)))
        self.vendor_dialect = protocol_options.get(
            "vendor_dialect",
            self.extra_params.get("vendor_dialect", "arista_eapi"),
        ).lower()

        self.token = self.extra_params.get("token") or protocol_options.get("token")
        self.base_url = f"{self.transport}://{self.host}:{self.port}"
        self._client: httpx.AsyncClient | None = None

    def _get_api_endpoint(self) -> str:
        """Resolve API path based on vendor dialect."""
        if "cisco" in self.vendor_dialect or "nxapi" in self.vendor_dialect:
            return "/ins"
        # Default: Arista eAPI
        return "/command-api"

    async def connect(self) -> None:
        """Initialize HTTP client for JSON-RPC communications."""
        if self._is_connected and self._client:
            return

        headers = {
            "Content-Type": "application/json",
            "User-Agent": "hzrukazeCockpit-VendorREST/1.0",
        }

        auth: httpx.Auth | None = None
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        elif self.username and self.password:
            auth = httpx.BasicAuth(self.username, self.password)

        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            headers=headers,
            auth=auth,
            verify=self.tls_verify,
            timeout=self.timeout,
        )
        self._is_connected = True
        logger.debug("Vendor REST client connected to %s (%s)", self.base_url, self.vendor_dialect)

    async def disconnect(self) -> None:
        """Close HTTP client session."""
        if self._client:
            await self._client.aclose()
            self._client = None
        self._is_connected = False
        logger.debug("Vendor REST client disconnected from %s", self.base_url)

    async def check_alive(self) -> bool:
        """Probe switch JSON-RPC endpoint with a basic version query."""
        if not self._client:
            await self.connect()
        assert self._client is not None

        endpoint = self._get_api_endpoint()
        if "cisco" in self.vendor_dialect or "nxapi" in self.vendor_dialect:
            body = {
                "ins_api": {
                    "version": "1.0",
                    "type": "cli_show",
                    "chunk": "0",
                    "sid": "1",
                    "input": "show version",
                    "output_format": "json",
                }
            }
        else:
            body = {
                "jsonrpc": "2.0",
                "method": "runCmds",
                "params": {"version": 1, "cmds": ["show version"], "format": "json"},
                "id": "probe",
            }

        try:
            resp = await self._client.post(endpoint, json=body)
            if resp.status_code in (200, 204):
                return True
            if resp.status_code in (401, 403):
                raise DeviceAuthError(f"Vendor API authentication failed: HTTP {resp.status_code}")
            return resp.status_code < 500
        except httpx.ConnectError as exc:
            raise DeviceConnectionError(f"Vendor API connection failed to {self.base_url}: {exc}") from exc
        except httpx.TimeoutException as exc:
            raise DeviceTimeoutError(f"Vendor API request timed out to {self.base_url}: {exc}") from exc
        except (DeviceConnectionError, DeviceAuthError, DeviceTimeoutError):
            raise
        except Exception as exc:
            raise DeviceConnectionError(f"Vendor API probe error: {exc}") from exc

    async def execute_command(self, cmd: str, timeout: float | None = None) -> ExecutionResult:
        """Execute command via Vendor JSON-RPC payload and extract structured JSON."""
        if not self._client:
            await self.connect()
        assert self._client is not None

        endpoint = self._get_api_endpoint()
        clean_cmd = cmd.strip()

        if "cisco" in self.vendor_dialect or "nxapi" in self.vendor_dialect:
            body = {
                "ins_api": {
                    "version": "1.0",
                    "type": "cli_show" if clean_cmd.lower().startswith("show") else "cli_conf",
                    "chunk": "0",
                    "sid": "1",
                    "input": clean_cmd,
                    "output_format": "json",
                }
            }
        else:
            # Arista eAPI
            body = {
                "jsonrpc": "2.0",
                "method": "runCmds",
                "params": {"version": 1, "cmds": [clean_cmd], "format": "json"},
                "id": f"exec_{int(time.time())}",
            }

        start_t = time.perf_counter()
        req_timeout = timeout or self.timeout

        try:
            resp = await self._client.post(endpoint, json=body, timeout=req_timeout)
            duration_ms = round((time.perf_counter() - start_t) * 1000, 2)

            data: dict[str, Any] | list[Any] | None = None
            try:
                data = resp.json()
            except Exception:
                pass

            structured_dict: dict[str, Any] | None = None
            if isinstance(data, dict):
                structured_dict = data
            elif isinstance(data, list) and data:
                structured_dict = {"results": data}

            status_val = ExecutionStatus.SUCCESS if resp.is_success else ExecutionStatus.FAILED
            stdout_text = json.dumps(data, indent=2, ensure_ascii=False) if data else resp.text

            return ExecutionResult(
                status=status_val,
                stdout=stdout_text,
                stderr="" if resp.is_success else f"HTTP {resp.status_code}: {resp.reason_phrase}",
                exit_code=0 if resp.is_success else resp.status_code,
                duration_ms=duration_ms,
                structured_data=structured_dict,
                extra={"vendor": self.vendor_dialect, "endpoint": endpoint},
            )
        except httpx.TimeoutException as exc:
            duration_ms = round((time.perf_counter() - start_t) * 1000, 2)
            return ExecutionResult(
                status=ExecutionStatus.TIMEOUT,
                stdout="",
                stderr=f"Vendor API operation timed out: {exc}",
                exit_code=124,
                duration_ms=duration_ms,
            )
        except Exception as exc:
            duration_ms = round((time.perf_counter() - start_t) * 1000, 2)
            return ExecutionResult(
                status=ExecutionStatus.FAILED,
                stdout="",
                stderr=f"Vendor API request failed: {exc}",
                exit_code=1,
                duration_ms=duration_ms,
            )
