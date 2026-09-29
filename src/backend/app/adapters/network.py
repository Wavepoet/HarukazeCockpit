"""Network Device SSH AAA Adapter with vendor dialects, auto-privilege escalation,

and pagination suppression.
"""

from __future__ import annotations

import asyncio
import logging
import os
import re
import time
from dataclasses import dataclass
from typing import Any

import asyncssh

from app.adapters.ansi import clean_terminal_output, strip_ansi
from app.adapters.base import (
    BaseDeviceAdapter,
    DeviceAdapterError,
    DeviceAuthError,
    DeviceConnectionError,
    DeviceTimeoutError,
    ExecutionResult,
    ExecutionStatus,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class VendorDialectConfig:
    """Dialect configuration for a network vendor."""

    vendor_name: str
    paging_cmd: str
    escalation_cmd: str | None
    unpriv_prompt_re: str
    priv_prompt_re: str
    password_prompt_re: str = r"(?:[Pp]assword|[Ss]ecret):\s*$"


VENDOR_CONFIGS: dict[str, VendorDialectConfig] = {
    "cisco": VendorDialectConfig(
        vendor_name="cisco",
        paging_cmd="terminal length 0",
        escalation_cmd="enable",
        unpriv_prompt_re=r"[\w\.-]+>\s*$",
        priv_prompt_re=r"[\w\.-]+#\s*$",
        password_prompt_re=r"(?:[Pp]assword|[Ss]ecret):\s*$",
    ),
    "huawei": VendorDialectConfig(
        vendor_name="huawei",
        paging_cmd="screen-length 0 temporary",
        escalation_cmd="super",
        unpriv_prompt_re=r"<[\w\.-]+>\s*$",
        priv_prompt_re=r"(?:\[[\w\.-]+\]|<[\w\.-]+>)\s*$",
        password_prompt_re=r"(?:[Pp]assword|[Ss]ecret):\s*$",
    ),
    "h3c": VendorDialectConfig(
        vendor_name="h3c",
        paging_cmd="screen-length 0 temporary",
        escalation_cmd="super",
        unpriv_prompt_re=r"<[\w\.-]+>\s*$",
        priv_prompt_re=r"(?:\[[\w\.-]+\]|<[\w\.-]+>)\s*$",
        password_prompt_re=r"(?:[Pp]assword|[Ss]ecret):\s*$",
    ),
    "arista": VendorDialectConfig(
        vendor_name="arista",
        paging_cmd="terminal length 0",
        escalation_cmd="enable",
        unpriv_prompt_re=r"[\w\.-]+>\s*$",
        priv_prompt_re=r"[\w\.-]+#\s*$",
        password_prompt_re=r"(?:[Pp]assword|[Ss]ecret):\s*$",
    ),
    "junos": VendorDialectConfig(
        vendor_name="junos",
        paging_cmd="set cli screen-length 0",
        escalation_cmd=None,
        unpriv_prompt_re=r"[\w\.-]+@[\w\.-]+>\s*$",
        priv_prompt_re=r"[\w\.-]+@[\w\.-]+[#%]\s*$",
        password_prompt_re=r"(?:[Pp]assword|[Ss]ecret):\s*$",
    ),
    "generic": VendorDialectConfig(
        vendor_name="generic",
        paging_cmd="terminal length 0",
        escalation_cmd="enable",
        unpriv_prompt_re=r"[>]\s*$",
        priv_prompt_re=r"[#\]]\s*$",
        password_prompt_re=r"(?:[Pp]assword|[Ss]ecret):\s*$",
    ),
}


class NetworkSSHAdapter(BaseDeviceAdapter):
    """Adapter for Network switches, routers, and firewalls over SSH AAA.

    Handles prompt-driven interactive PTY sessions, automatic Enable/Super escalation,
    paging suppression, and TACACS+ session trace logging.
    """

    def __init__(
        self,
        host: str,
        port: int = 22,
        username: str = "",
        password: str | None = None,
        enable_password: str | None = None,
        vendor: str = "generic",
        private_key: str | None = None,
        timeout: float = 30.0,
        device_id: str | None = None,
        known_hosts: str | None = None,
        auto_escalate: bool = True,
        auto_disable_paging: bool = True,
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
        self.vendor = vendor.lower()
        self.enable_password = enable_password or password
        self.known_hosts = known_hosts
        self.auto_escalate = auto_escalate
        self.auto_disable_paging = auto_disable_paging

        # Fetch dialect config or fallback to generic
        self.dialect = VENDOR_CONFIGS.get(self.vendor, VENDOR_CONFIGS["generic"])
        self._priv_re = re.compile(self.dialect.priv_prompt_re, re.MULTILINE)
        self._unpriv_re = re.compile(self.dialect.unpriv_prompt_re, re.MULTILINE)
        self._pwd_re = re.compile(self.dialect.password_prompt_re, re.MULTILINE)

        self._conn: asyncssh.SSHClientConnection | None = None
        self._process: asyncssh.SSHClientProcess | None = None
        self._session_active = False

    async def connect(self) -> None:
        """Establish SSH connection and open interactive PTY session with network device."""
        if self._conn is not None and not self._conn.is_closed() and self._session_active:
            return

        client_keys = []
        if self.private_key:
            try:
                client_keys.append(asyncssh.import_private_key(self.private_key))
            except (asyncssh.KeyImportError, ValueError, OSError) as e:
                raise DeviceAuthError(
                    f"Invalid private key for network device {self.host}: {e}"
                ) from e

        connect_kwargs: dict[str, Any] = {
            "host": self.host,
            "port": self.port,
            "username": self.username,
            "known_hosts": self.known_hosts,
        }
        if self.password:
            connect_kwargs["password"] = self.password
        if client_keys:
            connect_kwargs["client_keys"] = client_keys

        try:
            self._conn = await asyncio.wait_for(
                asyncssh.connect(**connect_kwargs),
                timeout=self.timeout,
            )
            # Create interactive PTY process
            self._process = await self._conn.create_process(
                term_type="vt100",
                term_size=(160, 48),
                encoding="utf-8",
                errors="replace",
            )
            self._session_active = True
            self._is_connected = True

            # Initial handshake: wait for prompt, escalate privilege, disable paging
            await self._initialize_network_session()

        except asyncssh.PermissionDenied as e:
            self._is_connected = False
            self._session_active = False
            raise DeviceAuthError(
                f"AAA authentication rejected for {self.username}@{self.host}: {e}"
            ) from e
        except TimeoutError as e:
            self._is_connected = False
            self._session_active = False
            raise DeviceTimeoutError(
                f"Connection timeout to network device {self.host}:{self.port}"
            ) from e
        except (asyncssh.Error, OSError) as e:
            self._is_connected = False
            self._session_active = False
            raise DeviceConnectionError(
                f"Failed to connect to network device {self.host}:{self.port}: {e}"
            ) from e

    async def _initialize_network_session(self) -> None:
        """Run handshake state machine: detect prompt, escalate privilege if unprivileged,

        and suppress paging.
        """
        # Read initial banner until any known prompt appears
        patterns = [self._priv_re, self._unpriv_re, self._pwd_re]
        matched_idx, _buffer = await self._read_until_any(patterns, timeout=self.timeout)

        # If password requested initially (some AAA consoles prompt for password again)
        if matched_idx == 2:
            if self.password:
                await self._write_line(self.password)
                matched_idx, _buffer = await self._read_until_any(
                    [self._priv_re, self._unpriv_re], timeout=self.timeout
                )
            else:
                raise DeviceAuthError(
                    f"Secondary password requested by {self.host} but none provided"
                )

        # Check if privilege escalation is needed
        if matched_idx == 1 and self.auto_escalate and self.dialect.escalation_cmd:
            await self._perform_escalation()

        # Disable paging to prevent --More-- hangs
        if self.auto_disable_paging and self.dialect.paging_cmd:
            await self._write_line(self.dialect.paging_cmd)
            # Wait for privileged prompt after paging command
            await self._read_until_any([self._priv_re], timeout=self.timeout)

    async def _perform_escalation(self) -> None:
        """Execute Enable/Super privilege escalation state machine."""
        if not self.dialect.escalation_cmd:
            return

        await self._write_line(self.dialect.escalation_cmd)
        # Device might ask for password or jump directly into privileged mode
        matched_idx, _buf = await self._read_until_any(
            [self._pwd_re, self._priv_re, self._unpriv_re], timeout=self.timeout
        )

        if matched_idx == 0:
            # Password prompt encountered
            secret = self.enable_password or self.password or ""
            await self._write_line(secret)
            # Confirm transition to privileged prompt
            p_idx, _p_buf = await self._read_until_any(
                [self._priv_re, self._unpriv_re], timeout=self.timeout
            )
            if p_idx != 0:
                raise DeviceAuthError(
                    f"Privilege escalation failed on {self.host}: incorrect secret or denied"
                )
        elif matched_idx == 1:
            # Jumped directly into privileged prompt without password prompt
            pass
        else:
            raise DeviceAuthError(f"Privilege escalation refused by {self.host}")

    async def _write_line(self, text: str) -> None:
        """Write a command line followed by newline to the PTY."""
        if self._process is None or self._process.stdin is None:
            raise DeviceConnectionError("Interactive PTY session is not available")
        self._process.stdin.write(text + "\n")
        await self._process.stdin.drain()

    async def _read_until_any(self, patterns: list[re.Pattern], timeout: float) -> tuple[int, str]:
        """Read from process stdout until one of the regex patterns matches the trailing output."""
        if self._process is None or self._process.stdout is None:
            raise DeviceConnectionError("Interactive PTY session is not available")

        accumulated = ""
        start_time = time.perf_counter()

        while True:
            elapsed = time.perf_counter() - start_time
            remaining = timeout - elapsed
            if remaining <= 0:
                raise DeviceTimeoutError(
                    f"Timed out waiting for prompt on {self.host} after {timeout}s"
                )

            try:
                # Read chunks
                chunk = await asyncio.wait_for(
                    self._process.stdout.read(4096),
                    timeout=remaining,
                )
            except TimeoutError:
                raise DeviceTimeoutError(
                    f"Timed out waiting for prompt on {self.host} after {timeout}s"
                )

            if not chunk:
                # EOF reached
                break

            accumulated += chunk
            cleaned = strip_ansi(accumulated)
            lines = [line.strip() for line in cleaned.splitlines() if line.strip()]
            last_line = lines[-1] if lines else ""

            # Test each pattern against the last line or the tail
            for idx, pat in enumerate(patterns):
                if pat.search(last_line) or pat.search(cleaned.rstrip()):
                    return idx, accumulated

        # If reached EOF without matching
        raise DeviceConnectionError(f"Session closed unexpectedly by remote host {self.host}")

    def _append_raw_log(self, raw_log_path: str | None, cmd: str, raw_output: str) -> None:
        """Append raw session byte/text stream to persistent log file with TACACS+ session trace metadata."""
        if not raw_log_path:
            return
        try:
            os.makedirs(os.path.dirname(os.path.abspath(raw_log_path)), exist_ok=True)
            with open(raw_log_path, "a", encoding="utf-8", errors="replace") as f:
                now_str = time.strftime("%Y-%m-%d %H:%M:%S")
                f.write(
                    f"\n--- [{now_str}] [AAA USER: {self.username} VENDOR: {self.vendor}] CMD: {cmd} ---\n"
                )
                f.write(raw_output)
                f.write("\n")
        except OSError as e:
            logger.warning("Failed appending raw log to %s: %s", raw_log_path, e)

    async def execute_command(
        self,
        cmd: str,
        timeout: float | None = None,
        raw_log_path: str | None = None,
    ) -> ExecutionResult:
        """Execute a network command in privileged mode and wait for prompt closure."""
        if not self._is_connected or self._process is None:
            raise DeviceConnectionError(f"Network adapter not connected to {self.host}")

        effective_timeout = timeout if timeout is not None else self.timeout
        start_time = time.perf_counter()

        try:
            # Send command
            await self._write_line(cmd)

            # Wait for privileged prompt
            _, raw_output = await self._read_until_any([self._priv_re], timeout=effective_timeout)
            duration_ms = (time.perf_counter() - start_time) * 1000.0

            self._append_raw_log(raw_log_path, cmd, raw_output)

            # Clean output and strip echoed command and trailing prompt
            cleaned = clean_terminal_output(raw_output)
            lines = cleaned.splitlines()

            # Filter out echoed command from start
            if lines and cmd.strip() in lines[0]:
                lines = lines[1:]

            # Filter out prompt from end
            if lines and (self._priv_re.search(lines[-1]) or self._unpriv_re.search(lines[-1])):
                lines = lines[:-1]

            final_output = "\n".join(lines).strip()

            return ExecutionResult(
                status=ExecutionStatus.SUCCESS,
                stdout=final_output,
                stderr="",
                exit_code=0,
                duration_ms=round(duration_ms, 2),
                structured_data=None,
                raw_log_path=raw_log_path,
            )

        except DeviceTimeoutError as e:
            duration_ms = (time.perf_counter() - start_time) * 1000.0
            error_msg = f"Network command timed out after {effective_timeout}s: {e}"
            self._append_raw_log(raw_log_path, cmd, f"\n[TIMEOUT] {error_msg}\n")
            return ExecutionResult(
                status=ExecutionStatus.TIMEOUT,
                stdout="",
                stderr=error_msg,
                exit_code=-1,
                duration_ms=round(duration_ms, 2),
                structured_data=None,
                raw_log_path=raw_log_path,
            )
        except (asyncssh.Error, OSError, RuntimeError) as e:
            duration_ms = (time.perf_counter() - start_time) * 1000.0
            error_msg = f"Network execution error on {self.host}: {e}"
            logger.error(error_msg)
            return ExecutionResult(
                status=ExecutionStatus.FAILED,
                stdout="",
                stderr=error_msg,
                exit_code=-1,
                duration_ms=round(duration_ms, 2),
                structured_data=None,
                raw_log_path=raw_log_path,
            )

    async def check_alive(self) -> bool:
        """Verify network session responsiveness with a no-op command."""
        if not self._is_connected or self._process is None:
            return False
        try:
            # An empty enter or ping command
            res = await self.execute_command("", timeout=5.0)
            return res.status == ExecutionStatus.SUCCESS
        except (DeviceAdapterError, asyncssh.Error, OSError):
            return False

    async def disconnect(self) -> None:
        """Close interactive PTY and terminate SSH connection."""
        if self._process is not None:
            try:
                if self._process.stdin is not None:
                    self._process.stdin.write("quit\n")
                    await self._process.stdin.drain()
            except (asyncssh.Error, OSError) as e:
                logger.debug("Failed sending quit to network PTY on %s: %s", self.host, e)
            try:
                self._process.close()
            except (asyncssh.Error, OSError) as e:
                logger.debug("Failed closing network process on %s: %s", self.host, e)
            self._process = None

        if self._conn is not None:
            self._conn.close()
            try:
                await self._conn.wait_closed()
            except (asyncssh.Error, OSError) as e:
                logger.debug("Failed closing network connection on %s: %s", self.host, e)
            self._conn = None

        self._session_active = False
        self._is_connected = False
