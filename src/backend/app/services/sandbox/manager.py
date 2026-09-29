"""Asynchronous Sandbox Manager managing ephemeral micro-containers via Docker Engine REST API."""

from __future__ import annotations

import asyncio
import copy
import logging
import time
from types import TracebackType
from typing import Any, Self

import httpx

from app.services.sandbox.drivers import get_driver
from app.services.sandbox.schemas import (
    SandboxExecutionError,
    SandboxExecutionRequest,
    SandboxExecutionResult,
)
from app.services.sandbox.self_preservation import SelfTargetFilter

logger = logging.getLogger(__name__)

# Maximum buffer limit for stdout/stderr before truncation (64KB)
MAX_OUTPUT_BYTES = 64 * 1024
TRUNCATION_NOTICE = "\n[TRUNCATED: OUTPUT_EXCEEDED_64KB]"

# Hardened security container configuration for Docker Engine REST API
HARDENED_HOST_CONFIG: dict[str, Any] = {
    "NetworkMode": "none",
    "ReadonlyRootfs": True,
    "Tmpfs": {
        "/tmp": "size=64m,noexec,nosuid",
        "/workspace": "size=128m,nosuid",
    },
    "CapDrop": ["ALL"],
    "SecurityOpt": ["no-new-privileges:true"],
    "PidsLimit": 50,
    "Memory": 256 * 1024 * 1024,
    "CpuQuota": 50000,
    "AutoRemove": True,
}


def demux_docker_stream(raw: bytes) -> tuple[str, str]:
    """Parse Docker multiplexed stdout/stderr stream (8-byte header per frame).

    Frame Header format:
      header[0]: stream type (1 = stdout, 2 = stderr, 0 = stdin)
      header[1..3]: reserved (must be 0x00, 0x00, 0x00)
      header[4..7]: frame length in big-endian uint32
    """
    if len(raw) < 8 or raw[0] not in (0, 1, 2) or raw[1:4] != b"\x00\x00\x00":
        return raw.decode("utf-8", errors="replace"), ""

    stdout_chunks: list[bytes] = []
    stderr_chunks: list[bytes] = []
    idx = 0
    total = len(raw)

    while idx + 8 <= total:
        stream_type = raw[idx]
        if stream_type not in (0, 1, 2) or raw[idx + 1 : idx + 4] != b"\x00\x00\x00":
            stdout_chunks.append(raw[idx:])
            break

        frame_len = int.from_bytes(raw[idx + 4 : idx + 8], byteorder="big")
        idx += 8
        if idx + frame_len > total:
            frame_len = total - idx
        chunk = raw[idx : idx + frame_len]
        idx += frame_len

        if stream_type == 1:
            stdout_chunks.append(chunk)
        elif stream_type == 2:
            stderr_chunks.append(chunk)
        else:
            stdout_chunks.append(chunk)

    stdout = b"".join(stdout_chunks).decode("utf-8", errors="replace")
    stderr = b"".join(stderr_chunks).decode("utf-8", errors="replace")
    return stdout, stderr


def truncate_output(text: str, max_bytes: int = MAX_OUTPUT_BYTES) -> tuple[str, bool]:
    """Truncate output text if UTF-8 byte length exceeds max_bytes."""
    encoded = text.encode("utf-8")
    if len(encoded) <= max_bytes:
        return text, False
    truncated_bytes = encoded[:max_bytes]
    truncated_text = truncated_bytes.decode("utf-8", errors="ignore")
    return f"{truncated_text}{TRUNCATION_NOTICE}", True


class SandboxManager:
    """Manages the full lifecycle of ephemeral execution micro-containers."""

    def __init__(
        self,
        docker_socket: str = "/var/run/docker.sock",
        base_url: str = "http://docker",
        client: httpx.AsyncClient | None = None,
        self_target_filter: SelfTargetFilter | None = None,
        use_docker_autoremove: bool = False,
    ) -> None:
        self.docker_socket = docker_socket
        self.base_url = base_url
        self._custom_client = client is not None
        self._client = client
        self.self_target_filter = self_target_filter or SelfTargetFilter()
        self.use_docker_autoremove = use_docker_autoremove

    def _get_client(self) -> httpx.AsyncClient:
        """Obtain or initialize the httpx AsyncClient with UDS transport."""
        if self._client is None:
            transport = httpx.AsyncHTTPTransport(uds=self.docker_socket)
            self._client = httpx.AsyncClient(transport=transport, base_url=self.base_url)
        return self._client

    async def aclose(self) -> None:
        """Close HTTP transport if internally owned."""
        if not self._custom_client and self._client is not None:
            await self._client.aclose()
            self._client = None

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    def build_container_config(
        self,
        request: SandboxExecutionRequest,
        command: list[str],
        env: dict[str, str],
    ) -> dict[str, Any]:
        """Construct Docker REST API container creation payload with strict hardening."""
        host_config = copy.deepcopy(HARDENED_HOST_CONFIG)
        # To reliably extract stdout/stderr before container destruction via REST API,
        # we disable daemon-side AutoRemove when managing destruction in client finally block.
        if not self.use_docker_autoremove:
            host_config["AutoRemove"] = False

        env_list = [f"{k}={v}" for k, v in env.items()]

        return {
            "Image": request.image_name,
            "Cmd": command,
            "User": "10001:10001",
            "WorkingDir": "/workspace",
            "Env": env_list,
            "HostConfig": host_config,
        }

    async def execute(self, request: SandboxExecutionRequest) -> SandboxExecutionResult:
        """Execute a script inside an ephemeral hardened sandbox container.

        Args:
            request: The sandbox execution request containing script and configuration.

        Returns:
            SandboxExecutionResult with stdout, stderr, exit code, and execution metadata.

        Raises:
            SelfTargetViolationError: If request references host or internal network.
            SandboxExecutionError: If container operations encounter fatal errors.
        """
        # 1. Enforce platform self-preservation invariant
        self.self_target_filter.validate_request(request)

        # 2. Resolve language driver and command
        driver = get_driver(request.language)
        cmd = driver.build_inline_command(request.code)
        merged_env = {**driver.get_default_env(), **request.env}

        client = self._get_client()
        container_config = self.build_container_config(request, cmd, merged_env)

        start_time = time.perf_counter()
        container_id: str | None = None
        is_timeout = False
        exit_code = 0
        raw_logs = b""
        error_message: str | None = None

        try:
            # 3. Create ephemeral container
            try:
                create_resp = await client.post("/containers/create", json=container_config)
            except (httpx.HTTPError, OSError) as exc:
                raise SandboxExecutionError(f"Failed to communicate with Docker Engine: {exc}") from exc

            if create_resp.status_code != 201:
                raise SandboxExecutionError(
                    f"Docker container creation failed with status {create_resp.status_code}: {create_resp.text}"
                )

            container_data = create_resp.json()
            container_id = container_data["Id"]
            short_id = container_id[:12]
            logger.info("Created ephemeral sandbox container: %s (Image: %s)", short_id, request.image_name)

            # 4. Start container
            start_resp = await client.post(f"/containers/{container_id}/start")
            if start_resp.status_code not in (204, 304):
                raise SandboxExecutionError(
                    f"Docker container start failed with status {start_resp.status_code}: {start_resp.text}"
                )

            # 5. Wait for completion with hard wall-clock timeout
            try:
                wait_resp = await asyncio.wait_for(
                    client.post(f"/containers/{container_id}/wait"),
                    timeout=request.timeout_seconds,
                )
                if wait_resp.status_code == 200:
                    wait_data = wait_resp.json()
                    exit_code = wait_data.get("StatusCode", 0)
                else:
                    logger.warning("Wait endpoint returned unexpected status: %d", wait_resp.status_code)
            except TimeoutError:
                is_timeout = True
                exit_code = 137
                error_message = f"Execution timed out after {request.timeout_seconds}s (SIGKILL applied)"
                logger.warning("Container %s timed out. Sending SIGKILL.", short_id)
                # Forcibly kill container immediately
                try:
                    await client.post(f"/containers/{container_id}/kill", params={"signal": "SIGKILL"})
                except (httpx.HTTPError, OSError) as kill_exc:
                    logger.debug("Container kill call returned: %s", kill_exc)

            # 6. Retrieve standard output and error streams
            try:
                logs_resp = await client.get(
                    f"/containers/{container_id}/logs",
                    params={"stdout": "true", "stderr": "true"},
                )
                if logs_resp.status_code == 200:
                    raw_logs = logs_resp.content
            except (httpx.HTTPError, OSError) as log_exc:
                logger.warning("Failed to collect logs from container %s: %s", short_id, log_exc)

        finally:
            # 7. Guaranteed ephemeral cleanup (即焚销毁)
            if container_id and not self.use_docker_autoremove:
                try:
                    del_resp = await client.delete(
                        f"/containers/{container_id}",
                        params={"v": "true", "force": "true"},
                    )
                    logger.debug("Destroyed ephemeral container %s: status %d", container_id[:12], del_resp.status_code)
                except (httpx.HTTPError, OSError) as del_exc:
                    logger.warning("Failed to destroy container %s: %s", container_id[:12], del_exc)

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)

        # 8. Demux streams and truncate at 64KB
        stdout_raw, stderr_raw = demux_docker_stream(raw_logs)
        stdout, t_stdout = truncate_output(stdout_raw)
        stderr, t_stderr = truncate_output(stderr_raw)
        is_truncated = t_stdout or t_stderr

        return SandboxExecutionResult(
            stdout=stdout,
            stderr=stderr,
            exit_code=exit_code,
            execution_time_ms=elapsed_ms,
            is_truncated=is_truncated,
            is_timeout=is_timeout,
            error_message=error_message,
            code_hash=request.code_hash,
            container_id=container_id[:12] if container_id else None,
        )
