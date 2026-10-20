"""Interactive WebSocket Web-PTY terminal gateway controller."""

from __future__ import annotations

import json
import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Query, WebSocket, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.audit_logs import get_audit_service
from app.db.session import get_db_session
from app.models.device import DeviceAsset
from app.models.user import User
from app.rules.engine import RuleEngine
from app.services.audit_service import AuditService
from app.services.device_service import resolve_device_credentials
from app.services.vault import OpenBaoClient, get_vault_client
from app.terminal.session import TerminalSessionManager

logger = logging.getLogger(__name__)

router = APIRouter(tags=["terminal"])
ws_router = APIRouter(prefix="/ws/v1", tags=["terminal"])


def get_terminal_session_manager(
    audit_service: Annotated[AuditService, Depends(get_audit_service)],
) -> TerminalSessionManager:
    """Dependency injector for TerminalSessionManager."""
    return TerminalSessionManager(
        rule_engine=RuleEngine(),
        audit_service=audit_service,
    )


async def _handle_terminal_session(
    websocket: WebSocket,
    device_id: int,
    operator: str,
    cols: int,
    rows: int,
    db: AsyncSession,
    vault_client: OpenBaoClient,
    session_manager: TerminalSessionManager,
) -> None:
    # 0. Authenticate caller via token
    from app.core.auth_security import decode_access_token

    token = websocket.query_params.get("token")
    if not token:
        # Check Authorization header / sec-websocket-protocol
        auth_header = websocket.headers.get("authorization")
        if auth_header and auth_header.lower().startswith("bearer "):
            token = auth_header[7:].strip()

    if not token:
        await websocket.close(code=4001, reason="Authentication token missing")
        return

    payload = decode_access_token(token)
    if not payload or not payload.get("sub"):
        await websocket.close(code=4001, reason="Invalid or expired token")
        return

    # Verify user exists and is active
    try:
        user_id_int = int(payload["sub"])
        user = await db.get(User, user_id_int)
        if not user or not user.is_active:
            await websocket.close(code=4001, reason="User inactive or not found")
            return
        # Override operator with authenticated username
        operator = user.username
    except Exception:
        await websocket.close(code=4001, reason="Authentication verification error")
        return

    await websocket.accept()

    # 1. Validate device exists
    device = await db.get(DeviceAsset, device_id)
    if not device:
        await websocket.send_text(json.dumps({"error": f"Device #{device_id} not found"}))
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Device not found")
        return

    # 1.1 Validate protocol supports interactive terminal
    device_proto = (getattr(device, "protocol", None) or "ssh").lower()
    if device_proto not in ("ssh", "telnet"):
        proto_upper = device_proto.upper()
        err_msg = (
            f"Interactive terminal requires CLI stream protocol (SSH or Telnet). "
            f"Device '{device.name}' is configured with protocol '{proto_upper}'."
        )
        await websocket.send_text(json.dumps({"error": err_msg}))
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Protocol unsupported for terminal")
        return

    # 2. Retrieve credentials just-in-time from OpenBao (with DB fallback and auto-rehydration)
    try:
        creds = await resolve_device_credentials(device, session=db, vault_client=vault_client)
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to read credentials for device %s: %s", device_id, exc)
        await websocket.send_text(json.dumps({"error": "Failed to read device credentials"}))
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Credential retrieval failure")
        return

    username = creds.get("username", "root")
    password = creds.get("password")
    private_key = creds.get("private_key")

    # 3. Connect to SSH PTY
    try:
        ssh_conn = await session_manager.connect_ssh(
            host=device.ip_address,
            port=device.port,
            username=username,
            password=password,
            private_key=private_key,
        )
    except Exception as exc:  # noqa: BLE001
        logger.error("SSH connection failed to %s:%s: %s", device.ip_address, device.port, exc)
        await websocket.send_text(json.dumps({"error": f"SSH connection failed: {exc}"}))
        await websocket.close(code=status.WS_1011_INTERNAL_ERROR, reason="SSH connection failed")
        return

    # 4. Create and run the interactive session
    session = session_manager.create_session(
        websocket=websocket,
        device=device,
        operator=operator,
        cols=cols,
        rows=rows,
    )
    try:
        await session.start(ssh_conn)
    except Exception as exc:  # noqa: BLE001
        logger.error("Terminal session %s encounter error: %s", session.session_id, exc)
    finally:
        session_manager.remove_session(session.session_id)
        await session.close()


@router.websocket("/devices/{device_id}/terminal")
async def websocket_terminal_api(
    websocket: WebSocket,
    device_id: int,
    operator: Annotated[str, Query(description="Operator username")] = "anonymous",
    cols: Annotated[int, Query(ge=10, le=500, description="Terminal columns")] = 80,
    rows: Annotated[int, Query(ge=5, le=200, description="Terminal rows")] = 24,
    db: Annotated[AsyncSession, Depends(get_db_session)] = None,
    vault_client: Annotated[OpenBaoClient, Depends(get_vault_client)] = None,
    session_manager: Annotated[TerminalSessionManager, Depends(get_terminal_session_manager)] = None,
) -> None:
    """Interactive terminal WebSocket mounted under API router."""
    await _handle_terminal_session(
        websocket=websocket,
        device_id=device_id,
        operator=operator,
        cols=cols,
        rows=rows,
        db=db,
        vault_client=vault_client,
        session_manager=session_manager,
    )


@ws_router.websocket("/devices/{device_id}/terminal")
async def websocket_terminal_ws(
    websocket: WebSocket,
    device_id: int,
    operator: Annotated[str, Query(description="Operator username")] = "anonymous",
    cols: Annotated[int, Query(ge=10, le=500, description="Terminal columns")] = 80,
    rows: Annotated[int, Query(ge=5, le=200, description="Terminal rows")] = 24,
    db: Annotated[AsyncSession, Depends(get_db_session)] = None,
    vault_client: Annotated[OpenBaoClient, Depends(get_vault_client)] = None,
    session_manager: Annotated[TerminalSessionManager, Depends(get_terminal_session_manager)] = None,
) -> None:
    """Interactive terminal WebSocket mounted under /ws/v1 prefix."""
    await _handle_terminal_session(
        websocket=websocket,
        device_id=device_id,
        operator=operator,
        cols=cols,
        rows=rows,
        db=db,
        vault_client=vault_client,
        session_manager=session_manager,
    )
