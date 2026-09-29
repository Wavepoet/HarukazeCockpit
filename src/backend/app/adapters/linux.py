"""Native Linux SSH Adapter with zero-disk Python JSON-stdio Pipeline."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from typing import Any

import asyncssh

from app.adapters.ansi import clean_terminal_output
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


class LinuxSSHAdapter(BaseDeviceAdapter):
    """Adapter for Linux servers over OpenSSH supporting exec mode, PTY sessions,

    and zero-disk in-memory Python pipelines.
    """

    def __init__(
        self,
        host: str,
        port: int = 22,
        username: str = "root",
        password: str | None = None,
        private_key: str | None = None,
        timeout: float = 30.0,
        device_id: str | None = None,
        known_hosts: str | None = None,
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
        self.known_hosts = known_hosts
        self._conn: asyncssh.SSHClientConnection | None = None

    async def connect(self) -> None:
        """Establish asynchronous SSH connection to the Linux server."""
        if self._conn is not None and not self._conn.is_closed():
            return

        client_keys = []
        if self.private_key:
            try:
                client_keys.append(asyncssh.import_private_key(self.private_key))
            except (asyncssh.KeyImportError, ValueError, OSError) as e:
                raise DeviceAuthError(f"Invalid private key for {self.host}: {e}") from e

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
            self._is_connected = True
        except asyncssh.PermissionDenied as e:
            self._is_connected = False
            raise DeviceAuthError(
                f"Authentication failed for {self.username}@{self.host}: {e}"
            ) from e
        except TimeoutError as e:
            self._is_connected = False
            raise DeviceTimeoutError(
                f"Connection timeout to {self.host}:{self.port} after {self.timeout}s"
            ) from e
        except (asyncssh.Error, OSError) as e:
            self._is_connected = False
            raise DeviceConnectionError(f"Failed to connect to {self.host}:{self.port}: {e}") from e

    async def disconnect(self) -> None:
        """Gracefully close the SSH connection."""
        if self._conn is not None:
            self._conn.close()
            try:
                await self._conn.wait_closed()
            except (asyncssh.Error, OSError) as e:
                logger.debug("Error while waiting for SSH close on %s: %s", self.host, e)
            self._conn = None
        self._is_connected = False

    def _append_raw_log(
        self, raw_log_path: str | None, prompt_or_cmd: str, raw_output: str
    ) -> None:
        """Helper to append raw byte/text stream to persistent log file if configured."""
        if not raw_log_path:
            return
        try:
            os.makedirs(os.path.dirname(os.path.abspath(raw_log_path)), exist_ok=True)
            with open(raw_log_path, "a", encoding="utf-8", errors="replace") as f:
                now_str = time.strftime("%Y-%m-%d %H:%M:%S")
                f.write(f"\n--- [{now_str}] CMD: {prompt_or_cmd} ---\n")
                f.write(raw_output)
                f.write("\n")
        except OSError as e:
            logger.warning("Failed appending raw log to %s: %s", raw_log_path, e)

    async def execute_command(
        self,
        cmd: str,
        timeout: float | None = None,
        use_pty: bool = False,
        raw_log_path: str | None = None,
    ) -> ExecutionResult:
        """Execute a shell command on the remote Linux host.

        Supports both non-interactive exec and interactive PTY mode.
        """
        if self._conn is None or self._conn.is_closed():
            raise DeviceConnectionError(f"Adapter is not connected to {self.host}")

        effective_timeout = timeout if timeout is not None else self.timeout
        start_time = time.perf_counter()

        try:
            term_type = "xterm" if use_pty else None
            result = await asyncio.wait_for(
                self._conn.run(cmd, check=False, term_type=term_type),
                timeout=effective_timeout,
            )
            duration_ms = (time.perf_counter() - start_time) * 1000.0

            raw_stdout = result.stdout or ""
            raw_stderr = result.stderr or ""
            combined_raw = raw_stdout + (f"\n[STDERR]\n{raw_stderr}" if raw_stderr else "")
            self._append_raw_log(raw_log_path, cmd, combined_raw)

            clean_stdout = clean_terminal_output(raw_stdout)
            clean_stderr = clean_terminal_output(raw_stderr)
            exit_code = result.exit_status if result.exit_status is not None else 0

            status = ExecutionStatus.SUCCESS if exit_code == 0 else ExecutionStatus.FAILED
            return ExecutionResult(
                status=status,
                stdout=clean_stdout,
                stderr=clean_stderr,
                exit_code=exit_code,
                duration_ms=round(duration_ms, 2),
                structured_data=None,
                raw_log_path=raw_log_path,
            )
        except TimeoutError:
            duration_ms = (time.perf_counter() - start_time) * 1000.0
            error_msg = f"Command timed out after {effective_timeout}s: {cmd}"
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
            error_msg = f"Execution error on {self.host}: {e}"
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

    async def run_python_pipeline(
        self,
        python_code: str,
        timeout: float | None = None,
        raw_log_path: str | None = None,
    ) -> ExecutionResult:
        """Stream Python code into the target host's `python3 -` via SSH stdin.

        Directly captures stdout and parses JSON dictionary with zero target disk writes.
        """
        if self._conn is None or self._conn.is_closed():
            raise DeviceConnectionError(f"Adapter is not connected to {self.host}")

        effective_timeout = timeout if timeout is not None else self.timeout
        start_time = time.perf_counter()

        try:
            # Stream python code through stdin into python3 -
            result = await asyncio.wait_for(
                self._conn.run("python3 -", input=python_code, check=False),
                timeout=effective_timeout,
            )
            duration_ms = (time.perf_counter() - start_time) * 1000.0

            raw_stdout = result.stdout or ""
            raw_stderr = result.stderr or ""
            self._append_raw_log(
                raw_log_path, "python3 - [pipeline]", raw_stdout + "\n" + raw_stderr
            )

            clean_stdout = clean_terminal_output(raw_stdout)
            clean_stderr = clean_terminal_output(raw_stderr)
            exit_code = result.exit_status if result.exit_status is not None else 0

            structured_data: dict[str, Any] | None = None
            if exit_code == 0 and clean_stdout:
                try:
                    structured_data = json.loads(clean_stdout)
                except (json.JSONDecodeError, ValueError):
                    structured_data = None

            status = (
                ExecutionStatus.SUCCESS
                if exit_code == 0 and structured_data is not None
                else ExecutionStatus.FAILED
            )
            return ExecutionResult(
                status=status,
                stdout=clean_stdout,
                stderr=clean_stderr,
                exit_code=exit_code,
                duration_ms=round(duration_ms, 2),
                structured_data=structured_data,
                raw_log_path=raw_log_path,
            )
        except TimeoutError:
            duration_ms = (time.perf_counter() - start_time) * 1000.0
            error_msg = f"Python pipeline timed out after {effective_timeout}s"
            self._append_raw_log(raw_log_path, "python3 - [pipeline]", f"\n[TIMEOUT] {error_msg}\n")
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
            logger.error("Pipeline execution error on %s: %s", self.host, e)
            return ExecutionResult(
                status=ExecutionStatus.FAILED,
                stdout="",
                stderr=f"Pipeline error: {e}",
                exit_code=-1,
                duration_ms=round(duration_ms, 2),
                structured_data=None,
                raw_log_path=raw_log_path,
            )

    async def collect_system_facts(self, timeout: float | None = None) -> ExecutionResult:
        """Zero-disk standard Linux system facts collector script executed via Python pipeline."""
        script = (
            "import sys, os, platform, json, time\n"
            "facts = {}\n"
            "try:\n"
            "    facts['platform'] = platform.platform()\n"
            "    facts['python_version'] = platform.python_version()\n"
            "    facts['architecture'] = platform.machine()\n"
            "    facts['hostname'] = platform.node()\n"
            "    facts['cpu_count'] = os.cpu_count()\n"
            "    if os.path.exists('/proc/uptime'):\n"
            "        with open('/proc/uptime') as f:\n"
            "            facts['uptime_seconds'] = float(f.readline().split()[0])\n"
            "    if os.path.exists('/proc/meminfo'):\n"
            "        mem = {}\n"
            "        with open('/proc/meminfo') as f:\n"
            "            for line in f:\n"
            "                parts = line.split(':')\n"
            "                if len(parts) == 2:\n"
            "                    mem[parts[0].strip()] = parts[1].strip()\n"
            "        facts['mem_total_kb'] = mem.get('MemTotal')\n"
            "        facts['mem_available_kb'] = mem.get('MemAvailable')\n"
            "    print(json.dumps(facts))\n"
            "except Exception as e:\n"
            "    sys.stderr.write(str(e))\n"
            "    sys.exit(1)\n"
        )
        return await self.run_python_pipeline(script, timeout=timeout)

    async def check_alive(self) -> bool:
        """Verify remote SSH connection and responsiveness."""
        if self._conn is None or self._conn.is_closed():
            return False
        try:
            res = await self.execute_command("echo ping", timeout=5.0)
            return res.status == ExecutionStatus.SUCCESS and "ping" in res.stdout
        except (DeviceAdapterError, asyncssh.Error, OSError):
            return False
