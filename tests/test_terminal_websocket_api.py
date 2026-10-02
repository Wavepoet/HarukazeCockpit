"""Integration tests for Web-PTY WebSocket endpoint, terminal proxy, and command defusal."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.testclient import TestClient

from app.api.v1.pty import get_terminal_session_manager
from app.db.session import get_db_session
from app.main import app
from app.models.device import DeviceAsset
from app.rules.engine import RuleEngine
from app.rules.registry import RuleRegistry
from app.services.audit_service import AuditService
from app.services.vault import OpenBaoClient, get_vault_client
from app.terminal.session import TerminalSessionManager


@pytest.fixture
def mock_rule_engine() -> RuleEngine:
    rules = [
        {
            "rule_id": "CMD-BLK-001",
            "name": "Block root deletion",
            "pattern": r"^rm\s+-rf\s+/",
            "action": "BLOCK",
            "risk_level": "CRITICAL",
            "target_category": "server",
            "target_platforms": ["all"],
            "reason": "Root deletion forbidden",
        }
    ]
    return RuleEngine(registry=RuleRegistry.from_rules(rules))


def test_websocket_terminal_lifecycle(tmp_path: Path, mock_rule_engine: RuleEngine):
    mock_db = AsyncMock(spec=AsyncSession)

    async def mock_get(model, device_id):
        if device_id == 1:
            return DeviceAsset(
                id=1,
                name="node-srv-01",
                ip_address="192.168.1.100",
                port=22,
                category="server",
                platform="ubuntu",
                auth_type="password",
                credential_ref="secret/devices/node-srv-01",
                description="Test server node",
            )
        return None

    mock_db.get = AsyncMock(side_effect=mock_get)

    async def override_get_db():
        yield mock_db

    mock_vault = MagicMock(spec=OpenBaoClient)
    mock_vault.read_credentials = AsyncMock(
        return_value={"username": "root", "password": "SecretPassword123"}
    )

    mock_audit = MagicMock(spec=AuditService)
    mock_audit.log_command_execution = AsyncMock(return_value=None)

    # Setup mock SSH Process and Connection
    stdout_queue: asyncio.Queue[str] = asyncio.Queue()
    stdout_queue.put_nowait("root@node-srv-01:~# ")

    mock_process = MagicMock()
    mock_process._running = True

    def mock_write(data: str):
        if data == "\x03":
            stdout_queue.put_nowait("^C\r\nroot@node-srv-01:~# ")
        elif "\r" in data:
            cmd = data.strip()
            stdout_queue.put_nowait(f"{cmd}\r\n[output of {cmd}]\r\nroot@node-srv-01:~# ")
        else:
            stdout_queue.put_nowait(data)

    mock_process.stdin = MagicMock()
    mock_process.stdin.write = MagicMock(side_effect=mock_write)
    mock_process.stdin.drain = AsyncMock(return_value=None)
    mock_process.change_terminal_size = MagicMock()

    def mock_close():
        mock_process._running = False

    mock_process.close = MagicMock(side_effect=mock_close)

    async def mock_read(_size):
        while mock_process._running:
            try:
                return await asyncio.wait_for(stdout_queue.get(), timeout=0.1)
            except TimeoutError:
                continue
        return ""

    mock_process.stdout = MagicMock()
    mock_process.stdout.read = AsyncMock(side_effect=mock_read)

    mock_ssh_conn = MagicMock()
    mock_ssh_conn.create_process = AsyncMock(return_value=mock_process)
    mock_ssh_conn.close = MagicMock()
    mock_ssh_conn.wait_closed = AsyncMock(return_value=None)

    session_manager = TerminalSessionManager(
        rule_engine=mock_rule_engine,
        audit_service=mock_audit,
        recordings_dir=str(tmp_path / "recordings"),
    )
    session_manager.connect_ssh = AsyncMock(return_value=mock_ssh_conn)

    app.dependency_overrides[get_db_session] = override_get_db
    app.dependency_overrides[get_vault_client] = lambda: mock_vault
    app.dependency_overrides[get_terminal_session_manager] = lambda: session_manager

    client = TestClient(app)

    # 1. Connect to non-existent device -> error and close
    with client.websocket_connect("/ws/v1/devices/999/terminal") as ws_bad:
        msg = ws_bad.receive_text()
        assert "not found" in msg.lower()

    # 2. Connect to existing device -> full-duplex session
    with client.websocket_connect("/ws/v1/devices/1/terminal?operator=alice") as ws:
        # Initial prompt echo from remote PTY
        welcome = ws.receive_text()
        assert "root@node-srv-01:~#" in welcome

        # Ping / Pong
        ws.send_text(json.dumps({"type": "ping"}))
        pong = ws.receive_text()
        assert json.loads(pong) == {"type": "pong"}

        # Resize control frame
        ws.send_text(json.dumps({"type": "resize", "cols": 132, "rows": 43}))
        mock_process.change_terminal_size.assert_called_with(132, 43)

        # Send safe command "uptime\r"
        ws.send_text("uptime\r")
        # Receive echo and output
        out = ws.receive_text()
        assert "uptime" in out

        # Send dangerous command interactively: characters then Enter
        ws.send_text("rm -rf /")
        out_chars = ws.receive_text()
        assert "rm -rf /" in out_chars

        ws.send_text("\r")
        # Verify bright-red warning was injected back to client
        defusal_warning = ws.receive_text()
        assert "CRITICAL DEFUSAL" in defusal_warning
        assert "CMD-BLK-001" in defusal_warning

        # Verify Enter was defused and replaced by \x03
        mock_process.stdin.write.assert_any_call("\x03")

    # Verify session recording file was generated
    recordings = list((tmp_path / "recordings").glob("*.cast"))
    assert len(recordings) == 1
    assert recordings[0].stat().st_size > 0

    # Cleanup overrides
    app.dependency_overrides.clear()


def test_websocket_terminal_errors_and_api_prefix(tmp_path: Path):
    mock_db = AsyncMock(spec=AsyncSession)

    async def mock_get(model, device_id):
        if device_id == 1:
            return DeviceAsset(
                id=1,
                name="node-srv-01",
                ip_address="192.168.1.100",
                port=22,
                category="server",
                platform="ubuntu",
                auth_type="password",
                credential_ref="secret/devices/node-srv-01",
                description="Test server node",
            )
        if device_id == 2:
            return DeviceAsset(
                id=2,
                name="node-failing-ssh",
                ip_address="192.168.1.200",
                port=22,
                category="server",
                platform="ubuntu",
                auth_type="password",
                credential_ref="secret/devices/failing",
                description="Test server failing ssh",
            )
        return None

    mock_db.get = AsyncMock(side_effect=mock_get)

    async def override_get_db():
        yield mock_db

    mock_vault = MagicMock(spec=OpenBaoClient)

    async def mock_read_creds(ref):
        if ref == "secret/devices/node-srv-01":
            return {"username": "root", "password": "SecretPassword123"}
        raise RuntimeError("Vault connection refused")

    mock_vault.read_credentials = AsyncMock(side_effect=mock_read_creds)

    session_manager = TerminalSessionManager(
        recordings_dir=str(tmp_path / "recordings"),
    )

    async def mock_connect_ssh(**kwargs):
        if kwargs.get("host") == "192.168.1.200":
            raise ConnectionRefusedError("SSH Connection refused")
        mock_proc = MagicMock()
        mock_proc._running = True
        mock_proc.stdout.read = AsyncMock(return_value="")
        mock_proc.stdin.write = MagicMock()
        mock_proc.close = MagicMock()
        mock_ssh = MagicMock()
        mock_ssh.create_process = AsyncMock(return_value=mock_proc)
        mock_ssh.close = MagicMock()
        mock_ssh.wait_closed = AsyncMock(return_value=None)
        return mock_ssh

    session_manager.connect_ssh = AsyncMock(side_effect=mock_connect_ssh)

    app.dependency_overrides[get_db_session] = override_get_db
    app.dependency_overrides[get_vault_client] = lambda: mock_vault
    app.dependency_overrides[get_terminal_session_manager] = lambda: session_manager

    client = TestClient(app)

    # 1. Test Vault error on device 2
    with client.websocket_connect("/ws/v1/devices/2/terminal") as ws_vault_err:
        msg = ws_vault_err.receive_text()
        assert "credential" in msg.lower()

    # 2. Test SSH connection failure
    async def mock_failing_vault(ref):
        return {"username": "root", "password": "pwd"}

    mock_vault.read_credentials = AsyncMock(side_effect=mock_failing_vault)
    with client.websocket_connect("/ws/v1/devices/2/terminal") as ws_ssh_err:
        msg = ws_ssh_err.receive_text()
        assert "ssh connection failed" in msg.lower()

    # 3. Test API v1 route prefix /api/v1/devices/1/terminal
    with client.websocket_connect("/api/v1/devices/1/terminal"):
        # PTY loop connects and closes normally
        pass

    app.dependency_overrides.clear()
