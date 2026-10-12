"""NETCONF device adapter: RFC 6241 / RFC 6242 XML-RPC over SSH subsystem engine."""

from __future__ import annotations

import asyncio
import logging
import re
import time
import xml.etree.ElementTree as ET
from typing import Any

import asyncssh

from app.adapters.base import (
    BaseDeviceAdapter,
    DeviceAuthError,
    DeviceConnectionError,
    DeviceTimeoutError,
    ExecutionResult,
    ExecutionStatus,
)

logger = logging.getLogger(__name__)

NETCONF_BASE_CAPABILITY = "urn:ietf:params:netconf:base:1.0"
NETCONF_EOM = "]]>]]>"


class NetconfAdapter(BaseDeviceAdapter):
    """Adapter for network equipment supporting RFC 6241 NETCONF XML-RPC over SSH."""

    def __init__(
        self,
        host: str,
        port: int = 830,
        username: str = "admin",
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
        self.datastore = protocol_options.get("datastore", "running")
        self._ssh_conn: asyncssh.SSHClientConnection | None = None
        self._reader: asyncssh.SSHReader | None = None
        self._writer: asyncssh.SSHWriter | None = None
        self.server_capabilities: list[str] = []
        self._session_id: str | None = None

    async def connect(self) -> None:
        """Establish SSH connection and open NETCONF subsystem."""
        if self._is_connected and self._ssh_conn:
            return

        client_keys = None
        if self.private_key:
            try:
                client_keys = [asyncssh.import_private_key(self.private_key)]
            except Exception as exc:
                raise DeviceAuthError(f"Invalid private key for NETCONF: {exc}") from exc

        try:
            self._ssh_conn = await asyncio.wait_for(
                asyncssh.connect(
                    host=self.host,
                    port=self.port,
                    username=self.username,
                    password=self.password,
                    client_keys=client_keys,
                    known_hosts=None,
                ),
                timeout=self.timeout,
            )
            # Open NETCONF subsystem
            chan, self._reader, self._writer = await self._ssh_conn.open_session(subsystem="netconf")
            self._is_connected = True
            logger.debug("NETCONF SSH subsystem opened on %s:%d", self.host, self.port)

            # Perform client-server <hello> exchange
            await self._exchange_hello()
        except asyncssh.PermissionDenied as exc:
            raise DeviceAuthError(f"NETCONF SSH authentication failed: {exc}") from exc
        except (TimeoutError, asyncio.TimeoutError) as exc:
            raise DeviceTimeoutError(f"NETCONF connection timed out to {self.host}:{self.port}") from exc
        except Exception as exc:
            raise DeviceConnectionError(f"NETCONF connection failed: {exc}") from exc

    async def _exchange_hello(self) -> None:
        """Send client <hello> and read server <hello> capabilities."""
        assert self._writer is not None and self._reader is not None

        client_hello = (
            f'<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<hello xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">\n'
            f'  <capabilities>\n'
            f"    <capability>{NETCONF_BASE_CAPABILITY}</capability>\n"
            f"  </capabilities>\n"
            f"</hello>{NETCONF_EOM}"
        )
        self._writer.write(client_hello)
        await self._writer.drain()

        # Read server hello
        data = await self._read_until_eom()
        caps = re.findall(r"<capability>(.*?)</capability>", data)
        self.server_capabilities = caps
        m_session = re.search(r"<session-id>(\d+)</session-id>", data)
        if m_session:
            self._session_id = m_session.group(1)
        logger.debug("NETCONF hello exchange complete, session-id=%s, caps=%d", self._session_id, len(caps))

    async def _read_until_eom(self) -> str:
        """Read data from stream until end-of-message marker ]]>]]>."""
        assert self._reader is not None
        buffer = ""
        while NETCONF_EOM not in buffer:
            chunk = await self._reader.read(4096)
            if not chunk:
                break
            if isinstance(chunk, bytes):
                chunk = chunk.decode("utf-8", errors="replace")
            buffer += chunk
        return buffer.replace(NETCONF_EOM, "").strip()

    async def disconnect(self) -> None:
        """Close NETCONF subsystem and SSH connection."""
        if self._writer:
            try:
                self._writer.close()
            except Exception:
                pass
            self._writer = None
            self._reader = None
        if self._ssh_conn:
            self._ssh_conn.close()
            self._ssh_conn = None
        self._is_connected = False

    async def check_alive(self) -> bool:
        """Verify reachability and successful hello handshake."""
        try:
            if not self._is_connected:
                await self.connect()
            return len(self.server_capabilities) > 0 or self._session_id is not None
        except Exception as exc:
            logger.warning("NETCONF check_alive failed for %s:%d: %s", self.host, self.port, exc)
            raise

    async def execute_command(self, cmd: str, timeout: float | None = None) -> ExecutionResult:
        """Dispatch a NETCONF XML RPC query or command."""
        if not self._is_connected:
            await self.connect()
        assert self._writer is not None and self._reader is not None

        clean_cmd = cmd.strip()
        msg_id = f"m_{int(time.time() * 1000)}"

        # If user passed raw inner tag, wrap in standard <rpc>
        if not clean_cmd.startswith("<rpc"):
            rpc_payload = (
                f'<rpc message-id="{msg_id}" xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">\n'
                f"  {clean_cmd}\n"
                f"</rpc>{NETCONF_EOM}"
            )
        else:
            rpc_payload = f"{clean_cmd}{NETCONF_EOM}"

        start_t = time.perf_counter()
        req_timeout = timeout or self.timeout

        try:
            self._writer.write(rpc_payload)
            await self._writer.drain()

            raw_resp = await asyncio.wait_for(self._read_until_eom(), timeout=req_timeout)
            duration_ms = round((time.perf_counter() - start_t) * 1000, 2)

            has_error = "<rpc-error>" in raw_resp
            status_val = ExecutionStatus.FAILED if has_error else ExecutionStatus.SUCCESS

            return ExecutionResult(
                status=status_val,
                stdout=raw_resp,
                stderr="RPC returned <rpc-error>" if has_error else "",
                exit_code=1 if has_error else 0,
                duration_ms=duration_ms,
                extra={"message_id": msg_id, "session_id": self._session_id},
            )
        except (TimeoutError, asyncio.TimeoutError) as exc:
            duration_ms = round((time.perf_counter() - start_t) * 1000, 2)
            return ExecutionResult(
                status=ExecutionStatus.TIMEOUT,
                stdout="",
                stderr=f"NETCONF RPC timed out after {req_timeout}s: {exc}",
                exit_code=124,
                duration_ms=duration_ms,
            )
        except Exception as exc:
            duration_ms = round((time.perf_counter() - start_t) * 1000, 2)
            return ExecutionResult(
                status=ExecutionStatus.FAILED,
                stdout="",
                stderr=f"NETCONF RPC error: {exc}",
                exit_code=1,
                duration_ms=duration_ms,
            )
