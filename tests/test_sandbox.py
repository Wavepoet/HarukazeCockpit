"""Unit and integration tests for Agent Multi-Language Execution Sandbox."""

from __future__ import annotations

import asyncio
import hashlib
import struct
from unittest.mock import patch

import httpx
import pytest
from pydantic import ValidationError

from app.services.sandbox.drivers import BashDriver, PythonDriver, get_driver
from app.services.sandbox.manager import (
    HARDENED_HOST_CONFIG,
    MAX_OUTPUT_BYTES,
    TRUNCATION_NOTICE,
    SandboxManager,
    demux_docker_stream,
    truncate_output,
)
from app.services.sandbox.schemas import (
    PROFILE_IMAGE_MAP,
    AgentProfile,
    LanguageType,
    SandboxExecutionError,
    SandboxExecutionRequest,
    SelfTargetViolationError,
)
from app.services.sandbox.self_preservation import SelfTargetFilter


def _create_docker_frame(stream_type: int, payload: bytes) -> bytes:
    """Helper to build a Docker multiplexed 8-byte frame."""
    header = struct.pack(">BxxxI", stream_type, len(payload))
    return header + payload


# ==============================================================================
# 1. Multi-Language Drivers Tests
# ==============================================================================


def test_python_driver() -> None:
    """Verify PythonDriver command assemblage, unbuffered flags, and default environment."""
    driver = PythonDriver()
    assert driver.language == LanguageType.PYTHON
    assert driver.script_filename == "script.py"

    # Default command
    cmd = driver.build_command()
    assert cmd == ["python3", "-u", "/workspace/script.py"]

    # Custom script path
    custom_cmd = driver.build_command("/tmp/custom_script.py")
    assert custom_cmd == ["python3", "-u", "/tmp/custom_script.py"]

    # Inline command
    inline_cmd = driver.build_inline_command("print('test')")
    assert inline_cmd == ["python3", "-u", "-c", "print('test')"]

    # Default environment
    env = driver.get_default_env()
    assert env.get("PYTHONUNBUFFERED") == "1"
    assert env.get("PYTHONDONTWRITEBYTECODE") == "1"


def test_bash_driver() -> None:
    """Verify BashDriver non-interactive and strict pipefail batch execution parameters."""
    driver = BashDriver()
    assert driver.language == LanguageType.BASH
    assert driver.script_filename == "script.sh"

    # Default command
    cmd = driver.build_command()
    assert cmd == ["bash", "--noprofile", "--norc", "-e", "-o", "pipefail", "/workspace/script.sh"]

    # Inline command
    inline_cmd = driver.build_inline_command("echo 'test'")
    assert inline_cmd == [
        "bash",
        "--noprofile",
        "--norc",
        "-e",
        "-o",
        "pipefail",
        "-c",
        "echo 'test'",
    ]

    # Default environment
    assert driver.get_default_env() == {}


def test_get_driver_factory() -> None:
    """Verify driver factory returns matching drivers or raises error for unsupported language."""
    py_driver = get_driver(LanguageType.PYTHON)
    assert isinstance(py_driver, PythonDriver)

    py_str_driver = get_driver("python")
    assert isinstance(py_str_driver, PythonDriver)

    bash_driver = get_driver(LanguageType.BASH)
    assert isinstance(bash_driver, BashDriver)

    bash_str_driver = get_driver("bash")
    assert isinstance(bash_str_driver, BashDriver)

    with pytest.raises(SandboxExecutionError, match="Unsupported sandbox execution language"):
        get_driver("ruby")


# ==============================================================================
# 2. Self-Preservation Filter (SelfTargetFilter) Tests
# ==============================================================================


def test_self_target_filter_loopback_detection() -> None:
    """Verify SelfTargetFilter detects standard loopback addresses and hostnames."""
    filter_inst = SelfTargetFilter()
    assert filter_inst.is_protected_target("127.0.0.1") is True
    assert filter_inst.is_protected_target("localhost") is True
    assert filter_inst.is_protected_target("::1") is True
    assert filter_inst.is_protected_target("0.0.0.0") is True
    # Whole 127.0.0.0/8 subnet is loopback
    assert filter_inst.is_protected_target("127.0.0.42") is True
    # External IP is not protected
    assert filter_inst.is_protected_target("8.8.8.8") is False
    assert filter_inst.is_protected_target("192.0.2.1") is False


def test_self_target_filter_blocks_target_ip_list() -> None:
    """Verify validation raises SelfTargetViolationError if target_ips contains host IP."""
    filter_inst = SelfTargetFilter(additional_protected_ips=["10.0.0.1"])
    assert filter_inst.is_protected_target("10.0.0.1") is True

    # Violating request
    req = SandboxExecutionRequest(
        code="print('testing')",
        language=LanguageType.PYTHON,
        target_ips=["10.0.0.1"],
    )
    with pytest.raises(SelfTargetViolationError) as exc_info:
        filter_inst.validate_request(req)
    assert "Self-target violation detected" in str(exc_info.value)
    assert exc_info.value.details.get("violating_target") == "10.0.0.1"


def test_self_target_filter_blocks_code_references() -> None:
    """Verify validation raises SelfTargetViolationError if code references localhost or host IP."""
    filter_inst = SelfTargetFilter(additional_protected_ips=["172.17.0.1"])

    # Script containing localhost
    req_localhost = SandboxExecutionRequest(
        code="import requests\nr = requests.get('http://localhost:8080')",
        language=LanguageType.PYTHON,
    )
    with pytest.raises(SelfTargetViolationError) as exc_info:
        filter_inst.validate_request(req_localhost)
    assert "localhost" in str(exc_info.value)

    # Script containing docker bridge IP
    req_docker_ip = SandboxExecutionRequest(
        code="curl http://172.17.0.1:8200/v1/sys/health",
        language=LanguageType.BASH,
    )
    with pytest.raises(SelfTargetViolationError) as exc_info2:
        filter_inst.validate_request(req_docker_ip)
    assert "172.17.0.1" in str(exc_info2.value)


def test_self_target_filter_allows_clean_request() -> None:
    """Verify clean request without host references passes without error."""
    filter_inst = SelfTargetFilter()
    req = SandboxExecutionRequest(
        code="result = 40 + 2\nprint(f'Result: {result}')",
        language=LanguageType.PYTHON,
        target_ips=["192.0.2.100"],
    )
    # Should not raise
    filter_inst.validate_request(req)


# ==============================================================================
# 3. Schemas, Hashes & Profiles Tests
# ==============================================================================


def test_sandbox_execution_schemas() -> None:
    """Verify request hashing, profile image resolution, and pydantic constraints."""
    code = "print('Hello World from Sandbox')"
    req = SandboxExecutionRequest(
        code=code,
        language=LanguageType.PYTHON,
        profile=AgentProfile.NETWORK,
        timeout_seconds=20.0,
    )

    expected_hash = hashlib.sha256(code.encode("utf-8")).hexdigest()
    assert req.code_hash == expected_hash
    assert req.image_name == PROFILE_IMAGE_MAP[AgentProfile.NETWORK]

    # Verify server profile
    req_server = SandboxExecutionRequest(code="echo 1", profile=AgentProfile.SERVER)
    assert req_server.image_name == PROFILE_IMAGE_MAP[AgentProfile.SERVER]

    # Timeout validation constraints
    with pytest.raises(ValidationError):
        SandboxExecutionRequest(code="print()", timeout_seconds=0.5)

    with pytest.raises(ValidationError):
        SandboxExecutionRequest(code="print()", timeout_seconds=65.0)


# ==============================================================================
# 4. Hardened Security Container Configuration Tests
# ==============================================================================


def test_hardened_container_configuration() -> None:
    """Verify all required security and isolation parameters are set in the Docker container payload."""
    manager = SandboxManager(use_docker_autoremove=False)
    req = SandboxExecutionRequest(
        code="print('test')",
        language=LanguageType.PYTHON,
        profile=AgentProfile.BASE,
        env={"CUSTOM_VAR": "foo"},
    )
    cmd = ["python3", "-u", "-c", "print('test')"]
    env = {"PYTHONUNBUFFERED": "1", "CUSTOM_VAR": "foo"}

    config = manager.build_container_config(req, cmd, env)

    assert config["Image"] == "hzrukaze-sandbox-base:latest"
    assert config["Cmd"] == cmd
    assert config["User"] == "10001:10001"
    assert config["WorkingDir"] == "/workspace"
    assert "PYTHONUNBUFFERED=1" in config["Env"]
    assert "CUSTOM_VAR=foo" in config["Env"]

    host_config = config["HostConfig"]
    assert host_config["NetworkMode"] == "none"
    assert host_config["ReadonlyRootfs"] is True
    assert host_config["CapDrop"] == ["ALL"]
    assert host_config["SecurityOpt"] == ["no-new-privileges:true"]
    assert host_config["PidsLimit"] == 50
    assert host_config["Memory"] == 256 * 1024 * 1024
    assert host_config["CpuQuota"] == 50000
    assert "/tmp" in host_config["Tmpfs"]
    assert "/workspace" in host_config["Tmpfs"]
    # Verify module constant has AutoRemove=True
    assert HARDENED_HOST_CONFIG["AutoRemove"] is True


# ==============================================================================
# 5. Output Demuxing & 64KB Truncation Tests
# ==============================================================================


def test_demux_docker_stream() -> None:
    """Verify demuxing of Docker multiplexed 8-byte framed streams."""
    stdout_data = b"Line 1: info output\nLine 2: results"
    stderr_data = b"Warning: depreciation notice"

    frame1 = _create_docker_frame(1, stdout_data)
    frame2 = _create_docker_frame(2, stderr_data)
    combined = frame1 + frame2

    stdout, stderr = demux_docker_stream(combined)
    assert stdout == stdout_data.decode("utf-8")
    assert stderr == stderr_data.decode("utf-8")


def test_demux_docker_stream_fallback() -> None:
    """Verify fallback for un-framed raw bytes."""
    plain = b"Plain un-multiplexed text output"
    stdout, stderr = demux_docker_stream(plain)
    assert stdout == plain.decode("utf-8")
    assert stderr == ""


def test_truncate_output_below_limit() -> None:
    """Verify output within 64KB is unchanged."""
    short_text = "Small log output"
    res, is_truncated = truncate_output(short_text, max_bytes=64 * 1024)
    assert res == short_text
    assert is_truncated is False


def test_truncate_output_exceeding_limit() -> None:
    """Verify output exceeding 64KB is truncated with standard notice."""
    large_payload = "A" * (70 * 1024)  # 70KB
    res, is_truncated = truncate_output(large_payload, max_bytes=MAX_OUTPUT_BYTES)
    assert is_truncated is True
    assert TRUNCATION_NOTICE in res
    prefix = res.replace(TRUNCATION_NOTICE, "")
    assert len(prefix.encode("utf-8")) == MAX_OUTPUT_BYTES


# ==============================================================================
# 6. Asynchronous Container Execution Lifecycle (Mocked Docker Transport)
# ==============================================================================


@pytest.mark.asyncio
async def test_sandbox_manager_successful_execution() -> None:
    """Verify full successful lifecycle: create -> start -> wait -> logs -> delete."""
    cid = "abc1234567890def"
    recorded_calls: list[str] = []

    stdout_bytes = _create_docker_frame(1, b"Execution success\nAnswer: 42\n")
    stderr_bytes = _create_docker_frame(2, b"")
    mock_logs = stdout_bytes + stderr_bytes

    def handler(request: httpx.Request) -> httpx.Response:
        url = request.url.path
        method = request.method
        recorded_calls.append(f"{method} {url}")

        if method == "POST" and url == "/containers/create":
            return httpx.Response(201, json={"Id": cid})
        if method == "POST" and url == f"/containers/{cid}/start":
            return httpx.Response(204)
        if method == "POST" and url == f"/containers/{cid}/wait":
            return httpx.Response(200, json={"StatusCode": 0})
        if method == "GET" and url == f"/containers/{cid}/logs":
            return httpx.Response(200, content=mock_logs)
        if method == "DELETE" and url == f"/containers/{cid}":
            return httpx.Response(204)

        return httpx.Response(404, json={"message": "Not Found"})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://docker") as client:
        manager = SandboxManager(client=client)
        req = SandboxExecutionRequest(
            code="print('Hello')",
            language=LanguageType.PYTHON,
            profile=AgentProfile.BASE,
        )
        result = await manager.execute(req)

        assert result.exit_code == 0
        assert "Execution success" in result.stdout
        assert "Answer: 42" in result.stdout
        assert result.stderr == ""
        assert result.is_timeout is False
        assert result.is_truncated is False
        assert result.container_id == cid[:12]
        assert result.code_hash == req.code_hash
        assert result.execution_time_ms > 0

    # Ensure all lifecycle methods were invoked in order
    assert "POST /containers/create" in recorded_calls
    assert f"POST /containers/{cid}/start" in recorded_calls
    assert f"POST /containers/{cid}/wait" in recorded_calls
    assert f"GET /containers/{cid}/logs" in recorded_calls
    assert f"DELETE /containers/{cid}" in recorded_calls


@pytest.mark.asyncio
async def test_sandbox_manager_timeout_handling() -> None:
    """Verify timeout triggers SIGKILL and sets is_timeout=True, exit_code=137."""
    cid = "timeout_container_id"
    recorded_calls: list[str] = []

    async def async_handler(request: httpx.Request) -> httpx.Response:
        url = request.url.path
        method = request.method
        recorded_calls.append(f"{method} {url}")

        if method == "POST" and url == "/containers/create":
            return httpx.Response(201, json={"Id": cid})
        if method == "POST" and url == f"/containers/{cid}/start":
            return httpx.Response(204)
        if method == "POST" and url == f"/containers/{cid}/wait":
            # Simulate infinite loop / long operation exceeding timeout
            await asyncio.sleep(0.3)
            return httpx.Response(200, json={"StatusCode": 0})
        if method == "POST" and url == f"/containers/{cid}/kill":
            return httpx.Response(204)
        if method == "GET" and url == f"/containers/{cid}/logs":
            return httpx.Response(200, content=b"")
        if method == "DELETE" and url == f"/containers/{cid}":
            return httpx.Response(204)

        return httpx.Response(404, json={"message": "Not Found"})

    transport = httpx.MockTransport(async_handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://docker") as client:
        manager = SandboxManager(client=client)
        req = SandboxExecutionRequest(
            code="while True: pass",
            language=LanguageType.PYTHON,
            timeout_seconds=1.0,  # Min allowed by schema is 1.0
        )
        original_wait_for = asyncio.wait_for

        async def fast_wait_for(fut, timeout):
            return await original_wait_for(fut, timeout=0.02)

        with patch("asyncio.wait_for", side_effect=fast_wait_for):
            result = await manager.execute(req)

        assert result.is_timeout is True
        assert result.exit_code == 137
        assert result.error_message is not None
        assert "timed out" in result.error_message
        assert f"POST /containers/{cid}/kill" in recorded_calls
        assert f"DELETE /containers/{cid}" in recorded_calls


@pytest.mark.asyncio
async def test_sandbox_manager_creation_failure() -> None:
    """Verify SandboxExecutionError is raised if container creation fails."""
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="Internal daemon error")

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://docker") as client:
        manager = SandboxManager(client=client)
        req = SandboxExecutionRequest(code="print(1)")
        with pytest.raises(SandboxExecutionError, match="Docker container creation failed"):
            await manager.execute(req)
