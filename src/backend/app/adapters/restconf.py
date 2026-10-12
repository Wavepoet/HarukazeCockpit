"""RESTCONF device adapter: RFC 8040 HTTPS/YANG JSON management engine."""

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


class RestconfAdapter(BaseDeviceAdapter):
    """Asynchronous RESTCONF adapter using HTTP/HTTPS and YANG JSON payloads."""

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
        # Default tls_verify is False for network devices which often use self-signed certs
        self.tls_verify = bool(protocol_options.get("tls_verify", self.extra_params.get("tls_verify", False)))
        self.base_path = protocol_options.get("base_path", self.extra_params.get("base_path", "/restconf")).rstrip("/")

        self.auth_method = protocol_options.get("auth_method", self.extra_params.get("auth_method", "basic"))
        self.token = self.extra_params.get("token") or protocol_options.get("token")
        self.api_key = self.extra_params.get("api_key") or protocol_options.get("api_key")

        self.base_url = f"{self.transport}://{self.host}:{self.port}"
        self._client: httpx.AsyncClient | None = None

    async def connect(self) -> None:
        """Initialize HTTP client session with credentials and headers."""
        if self._is_connected and self._client:
            return

        headers = {
            "Accept": "application/yang-data+json, application/json",
            "Content-Type": "application/yang-data+json",
            "User-Agent": "hzrukazeCockpit-RESTCONF/1.0",
        }

        auth: httpx.Auth | None = None
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        elif self.api_key:
            headers["X-API-Key"] = self.api_key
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
        logger.debug("RESTCONF client connected to %s", self.base_url)

    async def disconnect(self) -> None:
        """Close client HTTP session."""
        if self._client:
            await self._client.aclose()
            self._client = None
        self._is_connected = False
        logger.debug("RESTCONF client disconnected from %s", self.base_url)

    async def check_alive(self) -> bool:
        """Check reachability and authentication against RESTCONF endpoint."""
        if not self._client:
            await self.connect()
        assert self._client is not None

        # Try root restconf endpoint or data root
        target_path = f"{self.base_path}/data"
        try:
            resp = await self._client.get(target_path)
            if resp.status_code in (200, 204):
                return True
            if resp.status_code == 404:
                # Some devices return 404 on /data if empty, try base_path
                resp_base = await self._client.get(self.base_path)
                return resp_base.status_code in (200, 204)
            if resp.status_code in (401, 403):
                raise DeviceAuthError(f"RESTCONF authentication rejected: HTTP {resp.status_code}")
            return resp.status_code < 500
        except httpx.ConnectError as exc:
            raise DeviceConnectionError(f"RESTCONF connection failed to {self.base_url}: {exc}") from exc
        except httpx.TimeoutException as exc:
            raise DeviceTimeoutError(f"RESTCONF request timed out to {self.base_url}: {exc}") from exc
        except (DeviceConnectionError, DeviceAuthError, DeviceTimeoutError):
            raise
        except Exception as exc:
            raise DeviceConnectionError(f"RESTCONF unexpected probe error: {exc}") from exc

    async def execute_command(self, cmd: str, timeout: float | None = None) -> ExecutionResult:
        """Execute a RESTCONF operation formatted as an HTTP command or resource path.

        Format examples:
          - "GET data/ietf-interfaces:interfaces"
          - "data/ietf-interfaces:interfaces" (defaults to GET)
          - "PATCH data/ietf-interfaces:interfaces {\"ietf-interfaces:interfaces\": ...}"
        """
        if not self._client:
            await self.connect()
        assert self._client is not None

        parts = cmd.strip().split(maxsplit=2)
        if len(parts) >= 1 and parts[0].upper() in ("GET", "POST", "PATCH", "PUT", "DELETE", "HEAD"):
            method = parts[0].upper()
            rel_path = parts[1] if len(parts) > 1 else ""
            body_str = parts[2] if len(parts) > 2 else None
        else:
            method = "GET"
            rel_path = parts[0] if parts else ""
            body_str = parts[1] if len(parts) > 1 else None

        clean_path = rel_path.lstrip("/")
        full_path = f"{self.base_path}/{clean_path}" if clean_path else self.base_path

        payload = None
        if body_str:
            try:
                payload = json.loads(body_str)
            except Exception:
                payload = body_str

        start_t = time.perf_counter()
        req_timeout = timeout or self.timeout

        try:
            if method == "GET":
                resp = await self._client.get(full_path, timeout=req_timeout)
            elif method == "POST":
                resp = await self._client.post(full_path, json=payload if isinstance(payload, dict) else None, content=payload if isinstance(payload, str) else None, timeout=req_timeout)
            elif method == "PATCH":
                resp = await self._client.patch(full_path, json=payload if isinstance(payload, dict) else None, content=payload if isinstance(payload, str) else None, timeout=req_timeout)
            elif method == "PUT":
                resp = await self._client.put(full_path, json=payload if isinstance(payload, dict) else None, content=payload if isinstance(payload, str) else None, timeout=req_timeout)
            elif method == "DELETE":
                resp = await self._client.delete(full_path, timeout=req_timeout)
            else:
                resp = await self._client.request(method, full_path, timeout=req_timeout)

            duration_ms = round((time.perf_counter() - start_t) * 1000, 2)

            structured_data: dict[str, Any] | None = None
            try:
                structured_data = resp.json()
            except Exception:
                pass

            status_val = ExecutionStatus.SUCCESS if resp.is_success else ExecutionStatus.FAILED
            stdout_text = resp.text

            return ExecutionResult(
                status=status_val,
                stdout=stdout_text,
                stderr="" if resp.is_success else f"HTTP {resp.status_code}: {resp.reason_phrase}",
                exit_code=0 if resp.is_success else resp.status_code,
                duration_ms=duration_ms,
                structured_data=structured_data if isinstance(structured_data, dict) else None,
                extra={"status_code": resp.status_code, "headers": dict(resp.headers)},
            )
        except httpx.TimeoutException as exc:
            duration_ms = round((time.perf_counter() - start_t) * 1000, 2)
            return ExecutionResult(
                status=ExecutionStatus.TIMEOUT,
                stdout="",
                stderr=f"RESTCONF operation timed out after {req_timeout}s: {exc}",
                exit_code=124,
                duration_ms=duration_ms,
            )
        except Exception as exc:
            duration_ms = round((time.perf_counter() - start_t) * 1000, 2)
            return ExecutionResult(
                status=ExecutionStatus.FAILED,
                stdout="",
                stderr=f"RESTCONF request failed: {exc}",
                exit_code=1,
                duration_ms=duration_ms,
            )
