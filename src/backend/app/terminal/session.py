"""Interactive terminal session lifecycle, AsyncSSH PTY channel, and stream bridge."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import time
import uuid
from pathlib import Path
from typing import Any

import asyncssh
from fastapi import WebSocket, WebSocketDisconnect

from app.models.device import DeviceAsset
from app.rules.engine import RuleEngine
from app.services.audit_service import AuditService
from app.terminal.interceptor import TerminalInterceptor
from app.terminal.recorder import AsciinemaRecorder

logger = logging.getLogger(__name__)


class TerminalSession:
    """Manages an active PTY session between a WebSocket client and an SSH process."""

    def __init__(
        self,
        session_id: str,
        websocket: WebSocket,
        device: DeviceAsset,
        operator: str = "anonymous",
        rule_engine: RuleEngine | None = None,
        audit_service: AuditService | None = None,
        recorder: AsciinemaRecorder | None = None,
        cols: int = 80,
        rows: int = 24,
    ) -> None:
        self.session_id = session_id
        self.websocket = websocket
        self.device = device
        self.operator = operator
        self.cols = cols
        self.rows = rows
        self.recorder = recorder
        self.interceptor = TerminalInterceptor(
            device_id=device.id,
            device_name=device.name,
            category=device.category,
            platform=device.platform,
            operator=operator,
            session_id=session_id,
            rule_engine=rule_engine,
            audit_service=audit_service,
        )

        self._ssh_conn: asyncssh.SSHClientConnection | None = None
        self._ssh_process: any = None
        self._running: bool = False
        self._paused: bool = False

    async def start(self, ssh_conn: asyncssh.SSHClientConnection) -> None:
        """Initialize remote PTY process and start bidirectional streaming."""
        self._ssh_conn = ssh_conn
        self._running = True

        if self.recorder:
            try:
                self.recorder.start()
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "Failed to start Asciinema recorder for session %s: %s. Continuing session in unrecorded mode.",
                    self.session_id,
                    exc,
                )
                self.recorder = None

        # Open remote shell process with pty
        self._ssh_process = await ssh_conn.create_process(
            term_type="xterm-256color",
            term_size=(self.cols, self.rows),
            encoding="utf-8",
        )

        # Run client-to-remote and remote-to-client bridge tasks
        c2r_task = asyncio.create_task(self._client_to_remote_loop())
        r2c_task = asyncio.create_task(self._remote_to_client_loop())

        _done, pending = await asyncio.wait(
            [c2r_task, r2c_task],
            return_when=asyncio.FIRST_COMPLETED,
        )

        for task in pending:
            task.cancel()

        await self.close()

    async def _client_to_remote_loop(self) -> None:
        """Reads client keystrokes, runs interceptor, and forwards to remote PTY."""
        while self._running:
            try:
                data = await self.websocket.receive_text()
            except (WebSocketDisconnect, RuntimeError):
                break

            if not data:
                continue

            # Check if this frame is a JSON control frame (e.g. resize, ping)
            if data.startswith("{") and data.endswith("}"):
                try:
                    payload = json.loads(data)
                    msg_type = payload.get("type")
                    if msg_type == "resize":
                        new_cols = int(payload.get("cols", self.cols))
                        new_rows = int(payload.get("rows", self.rows))
                        self.cols, self.rows = new_cols, new_rows
                        if self._ssh_process and hasattr(self._ssh_process, "change_terminal_size"):
                            self._ssh_process.change_terminal_size(new_cols, new_rows)
                        continue
                    if msg_type == "ping":
                        await self.websocket.send_text(json.dumps({"type": "pong"}))
                        continue
                except (ValueError, TypeError):
                    # Not a valid control frame, treat as raw terminal keystrokes
                    pass

            if self._paused:
                # If paused for approval, ignore typing until unpaused
                continue

            # Process keystrokes through the interceptor
            res = await self.interceptor.process_keystrokes(data)

            if res.inject_to_client:
                try:
                    await self.websocket.send_text(res.inject_to_client)
                    if self.recorder:
                        self.recorder.record_output(res.inject_to_client)
                except Exception:  # noqa: BLE001
                    break

            if res.is_approval_required:
                self._paused = True

            if res.forward_to_remote and self._ssh_process:
                try:
                    self._ssh_process.stdin.write(res.forward_to_remote)
                    await self._ssh_process.stdin.drain()
                    if self.recorder:
                        self.recorder.record_input(res.forward_to_remote)
                except Exception:  # noqa: BLE001
                    break

    async def _remote_to_client_loop(self) -> None:
        """Reads remote PTY output and streams directly back to client WebSocket."""
        while self._running and self._ssh_process:
            try:
                out = await self._ssh_process.stdout.read(4096)
                if not out:
                    break
                await self.websocket.send_text(out)
                if self.recorder:
                    self.recorder.record_output(out)
            except Exception:  # noqa: BLE001
                break

    async def close(self) -> None:
        """Gracefully terminate PTY process, close SSH connection, and finish recording."""
        self._running = False
        if self._ssh_process:
            try:
                self._ssh_process.close()
            except Exception as exc:  # noqa: BLE001
                logger.debug("Error closing ssh process: %s", exc)
            self._ssh_process = None

        if self._ssh_conn:
            try:
                self._ssh_conn.close()
                await self._ssh_conn.wait_closed()
            except Exception as exc:  # noqa: BLE001
                logger.debug("Error closing ssh conn: %s", exc)
            self._ssh_conn = None

        if self.recorder:
            sha256 = self.recorder.close()
            logger.info("Session %s recording closed. SHA-256: %s", self.session_id, sha256)


def find_project_recordings_root() -> Path:
    """Locate the persistent `data/recordings` directory across development and production environments."""
    env_dir = os.environ.get("HZ_DATA_RECORDINGS_DIR")
    if env_dir:
        p = Path(env_dir)
        try:
            p.mkdir(parents=True, exist_ok=True)
            return p
        except OSError as e:
            logger.warning("Configured HZ_DATA_RECORDINGS_DIR (%s) inaccessible: %s", env_dir, e)

    # Traverse upward from current file to find workspace root with data/
    current = Path(__file__).resolve().parent
    for parent in [current, *current.parents]:
        data_dir = parent / "data"
        if data_dir.is_dir():
            rec_dir = data_dir / "recordings"
            try:
                rec_dir.mkdir(parents=True, exist_ok=True)
                return rec_dir
            except OSError as e:
                logger.warning("Failed provisioning %s: %s", rec_dir, e)

    # Fallback to current working directory data/recordings
    fallback = Path.cwd() / "data" / "recordings"
    try:
        fallback.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        logger.warning("Failed provisioning fallback %s: %s", fallback, e)
    return fallback


class TerminalSessionManager:
    """Manages active interactive PTY sessions and connection establishments."""

    def __init__(
        self,
        rule_engine: RuleEngine | None = None,
        audit_service: AuditService | None = None,
        recordings_dir: str | Path | None = None,
    ) -> None:
        self.rule_engine = rule_engine or RuleEngine()
        self.audit_service = audit_service
        self.recordings_dir = str(recordings_dir) if recordings_dir else str(find_project_recordings_root())
        self._active_sessions: dict[str, TerminalSession] = {}

    async def connect_ssh(
        self,
        host: str,
        port: int,
        username: str,
        password: str | None = None,
        private_key: str | None = None,
        timeout: float = 15.0,
    ) -> asyncssh.SSHClientConnection:
        """Establish AsyncSSH connection for the session."""
        client_keys = []
        if private_key:
            client_keys.append(asyncssh.import_private_key(private_key))

        kwargs: dict[str, Any] = {
            "host": host,
            "port": port,
            "username": username,
            "known_hosts": None,
        }
        if password:
            kwargs["password"] = password
        if client_keys:
            kwargs["client_keys"] = client_keys

        return await asyncio.wait_for(asyncssh.connect(**kwargs), timeout=timeout)

    def create_session(
        self,
        websocket: WebSocket,
        device: DeviceAsset,
        operator: str = "anonymous",
        cols: int = 80,
        rows: int = 24,
    ) -> TerminalSession:
        """Create and track a new TerminalSession instance."""
        session_id = f"term_{int(time.time())}_{uuid.uuid4().hex[:6]}"
        rec_path = f"{self.recordings_dir}/{session_id}.cast"
        recorder = AsciinemaRecorder(
            output_path=rec_path,
            width=cols,
            height=rows,
            title=f"hzrukaze-{device.name}-{session_id}",
        )

        session = TerminalSession(
            session_id=session_id,
            websocket=websocket,
            device=device,
            operator=operator,
            rule_engine=self.rule_engine,
            audit_service=self.audit_service,
            recorder=recorder,
            cols=cols,
            rows=rows,
        )
        self._active_sessions[session_id] = session
        return session

    def remove_session(self, session_id: str) -> None:
        """Remove a session from tracking."""
        self._active_sessions.pop(session_id, None)
