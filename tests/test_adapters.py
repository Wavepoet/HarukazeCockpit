"""Automated test suite for device adapters, ANSI sanitization, Linux pipelines,

Network AAA state machine, and Gateway dispatch.
"""

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from pydantic import ValidationError

from app.adapters.ansi import clean_terminal_output, normalize_newlines, strip_ansi
from app.adapters.base import (
    DeviceAdapterError,
    DeviceAuthError,
    DeviceConnectionError,
    DeviceTimeoutError,
    ExecutionResult,
    ExecutionStatus,
)
from app.adapters.gateway import DeviceAdapterGateway
from app.adapters.linux import LinuxSSHAdapter
from app.adapters.network import NetworkSSHAdapter
from app.models.device import DeviceAsset

# ---------------------------------------------------------------------------
# 1. Base Contracts & Result Model Tests
# ---------------------------------------------------------------------------


def test_execution_result_immutability() -> None:
    """Verify ExecutionResult immutability (frozen=True) and default values."""
    res = ExecutionResult(
        status=ExecutionStatus.SUCCESS,
        stdout="clean output",
        stderr="",
        exit_code=0,
        duration_ms=42.5,
        structured_data={"key": "val"},
        raw_log_path="/tmp/test.log",
    )
    assert res.status == ExecutionStatus.SUCCESS
    assert res.stdout == "clean output"
    assert res.duration_ms == 42.5
    assert res.structured_data == {"key": "val"}

    # Must raise error when attempting to mutate frozen model
    with pytest.raises(ValidationError):
        res.status = ExecutionStatus.FAILED  # type: ignore


def test_exception_hierarchy() -> None:
    """Verify custom exception inheritance."""
    assert issubclass(DeviceAuthError, DeviceAdapterError)
    assert issubclass(DeviceConnectionError, DeviceAdapterError)
    assert issubclass(DeviceTimeoutError, DeviceAdapterError)

    err = DeviceAuthError("auth rejected", details={"host": "192.168.1.1"})
    assert err.message == "auth rejected"
    assert err.details["host"] == "192.168.1.1"


# ---------------------------------------------------------------------------
# 2. ANSI Stripping & Normalization Tests
# ---------------------------------------------------------------------------


def test_ansi_color_and_csi_stripping() -> None:
    """Verify colored and formatted terminal sequences are completely stripped."""
    colored = "\x1b[31;1m[ERROR]\x1b[0m Service \x1b[33mfailed\x1b[0m to start"
    assert strip_ansi(colored) == "[ERROR] Service failed to start"

    # Terminal cursor/mode codes
    terminal_modes = "\x1b[?2004hecho test\x1b[?2004l\x1b[2K\x1b[1G"
    assert strip_ansi(terminal_modes).strip() == "echo test"


def test_newline_normalization() -> None:
    """Verify mixed and Windows/Network carriage returns are normalized to Unix newlines."""
    raw = "line1\r\r\nline2\r\nline3\rline4"
    normalized = normalize_newlines(raw)
    assert normalized == "line1\nline2\nline3\nline4"


def test_clean_terminal_output_comprehensive() -> None:
    """Verify end-to-end output cleaning with backspaces, colors, and line endings."""
    raw = "\x1b[32mSuccess:\x1b[0m Done\r\n\x1b[0m"
    assert clean_terminal_output(raw) == "Success: Done"


# ---------------------------------------------------------------------------
# 3. Linux SSH Adapter & Python Pipeline Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_linux_adapter_execute_command(tmp_path: Path) -> None:
    """Verify Linux exec mode command execution, exit code extraction, and raw logging."""
    adapter = LinuxSSHAdapter(host="192.168.1.10", username="root")

    mock_conn = MagicMock()
    mock_result = MagicMock()
    mock_result.stdout = "\x1b[32mLinux Host\x1b[0m\r\n"
    mock_result.stderr = ""
    mock_result.exit_status = 0
    mock_conn.run = AsyncMock(return_value=mock_result)
    mock_conn.is_closed = MagicMock(return_value=False)

    adapter._conn = mock_conn
    adapter._is_connected = True

    log_file = tmp_path / "linux_run.log"
    res = await adapter.execute_command("uname -a", raw_log_path=str(log_file))

    assert res.status == ExecutionStatus.SUCCESS
    assert res.stdout == "Linux Host"
    assert res.exit_code == 0
    assert res.duration_ms > 0
    assert log_file.exists()
    assert "CMD: uname -a" in log_file.read_text()


@pytest.mark.asyncio
async def test_linux_adapter_python_pipeline_success() -> None:
    """Verify zero-disk Python memory pipeline parses stdout JSON correctly."""
    adapter = LinuxSSHAdapter(host="192.168.1.10", username="root")

    mock_conn = MagicMock()
    mock_result = MagicMock()
    mock_result.stdout = '{"os": "Ubuntu 22.04", "cpu_count": 8, "uptime": 12345.6}\r\n'
    mock_result.stderr = ""
    mock_result.exit_status = 0
    mock_conn.run = AsyncMock(return_value=mock_result)
    mock_conn.is_closed = MagicMock(return_value=False)

    adapter._conn = mock_conn
    adapter._is_connected = True

    res = await adapter.run_python_pipeline(
        "import json; print(json.dumps({'test': 1}))"
    )

    assert res.status == ExecutionStatus.SUCCESS
    assert res.structured_data is not None
    assert res.structured_data["os"] == "Ubuntu 22.04"
    assert res.structured_data["cpu_count"] == 8


@pytest.mark.asyncio
async def test_linux_adapter_python_pipeline_bad_json() -> None:
    """Verify python pipeline handles non-JSON stdout gracefully without crashing."""
    adapter = LinuxSSHAdapter(host="192.168.1.10", username="root")

    mock_conn = MagicMock()
    mock_result = MagicMock()
    mock_result.stdout = "Traceback (most recent call last):\nImportError: No module"
    mock_result.stderr = "Error during execution"
    mock_result.exit_status = 1
    mock_conn.run = AsyncMock(return_value=mock_result)
    mock_conn.is_closed = MagicMock(return_value=False)

    adapter._conn = mock_conn
    adapter._is_connected = True

    res = await adapter.run_python_pipeline("bad script")

    assert res.status == ExecutionStatus.FAILED
    assert res.structured_data is None
    assert res.exit_code == 1


# ---------------------------------------------------------------------------
# 4. Network SSH Adapter & Privilege Escalation State Machine Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_network_adapter_escalation_and_paging() -> None:
    """Verify Cisco switch unprivileged -> enable -> secret -> paging suppression -> command flow."""
    adapter = NetworkSSHAdapter(
        host="10.0.0.1",
        username="admin",
        password="login_pass",
        enable_password="secret_pass",
        vendor="cisco",
    )

    # Simulated stream responses in order:
    # 1. Unprivileged prompt
    # 2. Password prompt after 'enable'
    # 3. Privileged prompt after secret
    # 4. Privileged prompt after 'terminal length 0'
    chunks = [
        "Cisco IOS Software\r\nSwitch>",
        "Password: ",
        "Switch#",
        "Switch#",
    ]

    mock_process = MagicMock()
    mock_process.stdin = MagicMock()
    mock_process.stdin.write = MagicMock()
    mock_process.stdin.drain = AsyncMock()

    chunk_idx = 0

    async def mock_read(n: int) -> str:
        nonlocal chunk_idx
        if chunk_idx < len(chunks):
            data = chunks[chunk_idx]
            chunk_idx += 1
            return data
        return ""

    mock_process.stdout = MagicMock()
    mock_process.stdout.read = AsyncMock(side_effect=mock_read)

    adapter._process = mock_process
    adapter._is_connected = True
    adapter._session_active = True

    # Test initialization state machine
    await adapter._initialize_network_session()

    # Verify escalation commands sent
    written_lines = [call[0][0] for call in mock_process.stdin.write.call_args_list]
    assert "enable\n" in written_lines
    assert "secret_pass\n" in written_lines
    assert "terminal length 0\n" in written_lines


@pytest.mark.asyncio
async def test_network_adapter_execute_command(tmp_path: Path) -> None:
    """Verify command execution, echoed command stripping, and prompt removal."""
    adapter = NetworkSSHAdapter(
        host="10.0.0.1",
        username="admin",
        vendor="cisco",
    )

    mock_process = MagicMock()
    mock_process.stdin = MagicMock()
    mock_process.stdin.write = MagicMock()
    mock_process.stdin.drain = AsyncMock()

    # Simulated command echo + output + closing prompt
    mock_process.stdout = MagicMock()
    mock_process.stdout.read = AsyncMock(
        return_value="show version\r\nCisco IOS Software, C2960 Software\r\nSwitch#"
    )

    adapter._process = mock_process
    adapter._is_connected = True

    log_path = tmp_path / "cisco_audit.log"
    result = await adapter.execute_command("show version", raw_log_path=str(log_path))

    assert result.status == ExecutionStatus.SUCCESS
    assert "Cisco IOS Software, C2960 Software" in result.stdout
    assert "show version" not in result.stdout  # Echoed line removed
    assert "Switch#" not in result.stdout  # Prompt line removed
    assert log_path.exists()
    assert "AAA USER: admin" in log_path.read_text()


@pytest.mark.asyncio
async def test_network_adapter_timeout_handling() -> None:
    """Verify command timeout safeguard halts execution and returns timeout status."""
    adapter = NetworkSSHAdapter(
        host="10.0.0.1",
        username="admin",
        vendor="cisco",
        timeout=0.1,
    )

    mock_process = MagicMock()
    mock_process.stdin = MagicMock()
    mock_process.stdin.write = MagicMock()
    mock_process.stdin.drain = AsyncMock()

    async def hang_forever(n: int) -> str:
        await asyncio.sleep(1.0)
        return "late"

    mock_process.stdout = MagicMock()
    mock_process.stdout.read = AsyncMock(side_effect=hang_forever)

    adapter._process = mock_process
    adapter._is_connected = True

    result = await adapter.execute_command("slow command", timeout=0.05)
    assert result.status == ExecutionStatus.TIMEOUT
    assert result.exit_code == -1
    assert "timed out" in result.stderr


# ---------------------------------------------------------------------------
# 5. Device Adapter Gateway Tests
# ---------------------------------------------------------------------------


def test_gateway_platform_resolution() -> None:
    """Verify Gateway accurately maps platform types to adapters and dialects."""
    gw = DeviceAdapterGateway()

    # Linux server platforms
    assert gw.resolve_adapter_class("ubuntu", "server") is LinuxSSHAdapter
    assert gw.resolve_adapter_class("debian") is LinuxSSHAdapter
    assert gw.resolve_adapter_class("centos") is LinuxSSHAdapter

    # Network platforms
    assert gw.resolve_adapter_class("cisco_ios", "network") is NetworkSSHAdapter
    assert gw.resolve_adapter_class("huawei_vrp") is NetworkSSHAdapter
    assert gw.resolve_adapter_class("h3c") is NetworkSSHAdapter
    assert gw.resolve_adapter_class("junos") is NetworkSSHAdapter

    # Dialect mapping
    assert gw.resolve_vendor_dialect("cisco_nxos") == "cisco"
    assert gw.resolve_vendor_dialect("huawei_vrp") == "huawei"
    assert gw.resolve_vendor_dialect("h3c_comware") == "h3c"
    assert gw.resolve_vendor_dialect("junos") == "junos"
    assert gw.resolve_vendor_dialect("unknown_switch") == "generic"


def test_gateway_create_adapter_from_model() -> None:
    """Verify Gateway instantiates properly configured adapter from DeviceAsset ORM model."""
    gw = DeviceAdapterGateway()

    device = DeviceAsset(
        id=101,
        name="core-sw-01",
        ip_address="10.10.1.1",
        port=22,
        category="network",
        platform="cisco_ios",
        auth_type="password",
        credential_ref="secret/devices/core-sw-01",
    )

    adapter = gw.create_adapter(
        device,
        credentials={
            "username": "netadmin",
            "password": "netpassword",
            "enable_password": "enpassword",
        },
    )
    assert isinstance(adapter, NetworkSSHAdapter)
    assert adapter.host == "10.10.1.1"
    assert adapter.username == "netadmin"
    assert adapter.vendor == "cisco"
    assert adapter.enable_password == "enpassword"


def test_gateway_log_path_generation(tmp_path: Path) -> None:
    """Verify Gateway generates structured log path data/logs/{device_id}/{run_id}.log."""
    gw = DeviceAdapterGateway(base_log_dir=tmp_path)
    log_path = gw.resolve_log_path(device_id=42, run_id="run_abc123")

    expected = tmp_path / "42" / "run_abc123.log"
    assert Path(log_path) == expected
    assert (tmp_path / "42").is_dir()


def test_gateway_path_traversal_sanitization(tmp_path: Path) -> None:
    """Verify Gateway sanitizes malicious device_id and run_id containing directory traversal."""
    gw = DeviceAdapterGateway(base_log_dir=tmp_path)
    log_path = gw.resolve_log_path(device_id="../../etc", run_id="../secret/payload")

    resolved_path = Path(log_path).resolve()
    # Must stay strictly inside tmp_path / base_log_dir
    assert resolved_path.is_relative_to(tmp_path.resolve())
    assert ".." not in Path(log_path).name


@pytest.mark.asyncio
async def test_gateway_run_pipeline_linux_and_network(tmp_path: Path) -> None:
    """Verify gateway run_pipeline executes on Linux and rejects network platforms."""
    gw = DeviceAdapterGateway(base_log_dir=tmp_path)

    # 1. Network platform rejection
    net_device = {
        "id": 1,
        "category": "network",
        "platform": "cisco_ios",
        "ip_address": "10.0.0.1",
    }
    net_result = await gw.run_pipeline(net_device, python_code="print('test')")
    assert net_result.status == ExecutionStatus.FAILED
    assert "not supported on network platform" in net_result.stderr

    # 2. Linux platform execution
    linux_device = {
        "id": 2,
        "category": "server",
        "platform": "ubuntu",
        "ip_address": "10.0.0.2",
    }
    mock_adapter = MagicMock(spec=LinuxSSHAdapter)
    mock_adapter.__aenter__ = AsyncMock(return_value=mock_adapter)
    mock_adapter.__aexit__ = AsyncMock(return_value=None)
    mock_adapter.run_python_pipeline = AsyncMock(
        return_value=ExecutionResult(
            status=ExecutionStatus.SUCCESS,
            stdout="{}",
            structured_data={"status": "ok"},
            exit_code=0,
            duration_ms=15.0,
            raw_log_path=None,
        )
    )

    gw.create_adapter = MagicMock(return_value=mock_adapter)  # type: ignore[method-assign]
    linux_result = await gw.run_pipeline(
        linux_device, python_code="import sys; sys.exit(0)"
    )
    assert linux_result.status == ExecutionStatus.SUCCESS
    assert linux_result.structured_data == {"status": "ok"}
    assert linux_result.raw_log_path is not None
