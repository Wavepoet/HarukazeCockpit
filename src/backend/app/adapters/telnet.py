"""Telnet device adapter: Interactive CLI state machine for legacy equipment."""

from __future__ import annotations

import asyncio
import logging
import re
import time
from typing import Any

from app.adapters.ansi import normalize_newlines, strip_ansi
from app.adapters.base import (
    BaseDeviceAdapter,
    DeviceAuthError,
    DeviceConnectionError,
    DeviceTimeoutError,
    ExecutionResult,
    ExecutionStatus,
)

logger = logging.getLogger(__name__)


class TelnetAdapter(BaseDeviceAdapter):
    """Adapter for legacy network equipment using Telnet CLI with character set decoding."""

    def __init__(
        self,
        host: str,
        port: int = 23,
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
        self.encoding = protocol_options.get("encoding", self.extra_params.get("encoding", "utf-8")).lower()
        self.enable_password = (
            self.extra_params.get("enable_password")
            or protocol_options.get("enable_password")
            or self.extra_params.get("secret")
        )

        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._prompt: str = ""

    def _decode_bytes(self, data: bytes) -> str:
        """Decode raw bytes using configured encoding with graceful replacement."""
        try:
            return data.decode(self.encoding, errors="replace")
        except Exception:
            return data.decode("utf-8", errors="replace")

    async def connect(self) -> None:
        """Connect to Telnet port and authenticate through interactive prompts."""
        if self._is_connected and self._writer:
            return

        try:
            self._reader, self._writer = await asyncio.wait_for(
                asyncio.open_connection(self.host, self.port),
                timeout=self.timeout,
            )
            self._is_connected = True
            logger.debug("Telnet socket connected to %s:%d", self.host, self.port)

            # Authenticate if credentials provided
            if self.password or self.username:
                await self._login()
        except (TimeoutError, asyncio.TimeoutError) as exc:
            raise DeviceTimeoutError(f"Telnet connection timed out to {self.host}:{self.port}") from exc
        except Exception as exc:
            raise DeviceConnectionError(f"Telnet connection failed: {exc}") from exc

    async def _read_until_pattern(self, pattern: str, timeout: float = 10.0) -> str:
        """Read stream until regex pattern is encountered."""
        assert self._reader is not None
        regex = re.compile(pattern, re.IGNORECASE)
        buffer = ""
        start_t = time.perf_counter()

        while not regex.search(buffer):
            if time.perf_counter() - start_t > timeout:
                break
            try:
                chunk = await asyncio.wait_for(self._reader.read(1024), timeout=1.0)
                if not chunk:
                    break
                buffer += self._decode_bytes(chunk)
            except (TimeoutError, asyncio.TimeoutError):
                continue
        return buffer

    async def _login(self) -> None:
        """Handle username and password prompts and optional enable escalation."""
        assert self._writer is not None
        banner_buf = await self._read_until_pattern(r"(login:|username:|password:|[>#])", timeout=5.0)

        if re.search(r"(login:|username:)", banner_buf, re.IGNORECASE):
            if self.username:
                self._writer.write(f"{self.username}\n".encode(self.encoding))
                await self._writer.drain()
                await self._read_until_pattern(r"password:", timeout=5.0)

        if self.password:
            self._writer.write(f"{self.password}\n".encode(self.encoding))
            await self._writer.drain()

        # Read prompt after login
        prompt_buf = await self._read_until_pattern(r"([>#])", timeout=5.0)
        if ">" in prompt_buf and self.enable_password:
            # Escalate to privileged mode
            self._writer.write(b"enable\n")
            await self._writer.drain()
            await self._read_until_pattern(r"password:", timeout=5.0)
            self._writer.write(f"{self.enable_password}\n".encode(self.encoding))
            await self._writer.drain()
            prompt_buf = await self._read_until_pattern(r"#", timeout=5.0)

        m = re.search(r"([\w\.-]+[>#])", prompt_buf)
        if m:
            self._prompt = m.group(1)

    async def disconnect(self) -> None:
        """Close Telnet socket."""
        if self._writer:
            try:
                self._writer.close()
                await self._writer.wait_closed()
            except Exception:
                pass
            self._writer = None
            self._reader = None
        self._is_connected = False

    async def check_alive(self) -> bool:
        """Probe reachability by verifying socket connection and login banner."""
        try:
            if not self._is_connected:
                await self.connect()
            return self._is_connected
        except Exception:
            return False

    async def execute_command(self, cmd: str, timeout: float | None = None) -> ExecutionResult:
        """Execute command over Telnet session and read until prompt returns."""
        if not self._is_connected:
            await self.connect()
        assert self._writer is not None and self._reader is not None

        start_t = time.perf_counter()
        req_timeout = timeout or self.timeout

        try:
            self._writer.write(f"{cmd.strip()}\n".encode(self.encoding))
            await self._writer.drain()

            expected_prompt = re.escape(self._prompt) if self._prompt else r"[>#]"
            raw_output = await asyncio.wait_for(
                self._read_until_pattern(expected_prompt, timeout=req_timeout),
                timeout=req_timeout,
            )
            duration_ms = round((time.perf_counter() - start_t) * 1000, 2)
            cleaned = strip_ansi(normalize_newlines(raw_output))

            return ExecutionResult(
                status=ExecutionStatus.SUCCESS,
                stdout=cleaned,
                stderr="",
                exit_code=0,
                duration_ms=duration_ms,
                extra={"encoding": self.encoding},
            )
        except (TimeoutError, asyncio.TimeoutError) as exc:
            duration_ms = round((time.perf_counter() - start_t) * 1000, 2)
            return ExecutionResult(
                status=ExecutionStatus.TIMEOUT,
                stdout="",
                stderr=f"Telnet command timed out after {req_timeout}s: {exc}",
                exit_code=124,
                duration_ms=duration_ms,
            )
        except Exception as exc:
            duration_ms = round((time.perf_counter() - start_t) * 1000, 2)
            return ExecutionResult(
                status=ExecutionStatus.FAILED,
                stdout="",
                stderr=f"Telnet execution error: {exc}",
                exit_code=1,
                duration_ms=duration_ms,
            )
