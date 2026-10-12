"""Device management and command execution proxy REST API controller."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.base import DeviceAdapterError
from app.db.session import get_db_session
from app.rules.models import ApprovalRequiredError, SecurityBlockError
from app.schemas.device import (
    DeviceCreateRequest,
    DeviceExecuteRequest,
    DeviceExecuteResponse,
    DevicePageResponse,
    DeviceResponse,
    DeviceUpdateRequest,
)
from app.services.device_service import DeviceNotFoundError, DeviceService
from app.services.vault import VaultError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/devices", tags=["devices"])


def get_device_service() -> DeviceService:
    """Dependency injector for DeviceService."""
    return DeviceService()


@router.post(
    "",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new device asset",
)
async def create_device(
    payload: DeviceCreateRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    service: Annotated[DeviceService, Depends(get_device_service)],
) -> DeviceResponse:
    """Create a new device asset. Credentials are stored in OpenBao and strictly excluded from response."""
    credentials_dict = payload.credentials.model_dump(exclude_none=True) if payload.credentials else None

    try:
        device = await service.create_device(
            session=session,
            name=payload.name,
            ip_address=payload.ip_address,
            port=payload.port,
            category=payload.category,
            protocol=payload.protocol,
            platform=payload.platform,
            auth_type=payload.auth_type,
            credential_ref=payload.credential_ref,
            credentials=credentials_dict,
            description=payload.description,
            protocol_options=payload.protocol_options,
            extra_metadata=payload.extra_metadata,
        )
        return DeviceResponse.model_validate(device)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except VaultError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"OpenBao credential storage error: {exc}",
        ) from exc


@router.get(
    "",
    response_model=DevicePageResponse,
    summary="List device assets with optional filters",
)
async def list_devices(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    service: Annotated[DeviceService, Depends(get_device_service)],
    category: str | None = Query(None, description="Filter by category: server or network"),
    platform: str | None = Query(None, description="Filter by platform dialect"),
    device_status: str | None = Query(None, alias="status", description="Filter by status: online, offline, unreachable"),
    limit: int = Query(50, ge=1, le=200, description="Items per page"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
) -> DevicePageResponse:
    """List devices. Returned attributes are stripped of all secrets."""
    devices, total = await service.list_devices(
        session=session,
        category=category,
        platform=platform,
        status=device_status,
        limit=limit,
        offset=offset,
    )
    items = [DeviceResponse.model_validate(d) for d in devices]
    return DevicePageResponse(items=items, total=total, limit=limit, offset=offset)


@router.get(
    "/{device_id}",
    response_model=DeviceResponse,
    summary="Get device details by ID",
)
async def get_device(
    device_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    service: Annotated[DeviceService, Depends(get_device_service)],
) -> DeviceResponse:
    """Retrieve details for a specific device asset."""
    device = await service.get_device(session=session, device_id=device_id)
    if not device:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Device {device_id} not found")
    return DeviceResponse.model_validate(device)


@router.patch(
    "/{device_id}",
    response_model=DeviceResponse,
    summary="Update device asset configuration and optional credentials",
)
async def update_device(
    device_id: int,
    payload: DeviceUpdateRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    service: Annotated[DeviceService, Depends(get_device_service)],
) -> DeviceResponse:
    """Update device metadata, extra attributes (tags, collector_template), or credentials."""
    credentials_dict = payload.credentials.model_dump(exclude_none=True) if payload.credentials else None

    try:
        device = await service.update_device(
            session=session,
            device_id=device_id,
            name=payload.name,
            ip_address=payload.ip_address,
            port=payload.port,
            category=payload.category,
            protocol=payload.protocol,
            platform=payload.platform,
            auth_type=payload.auth_type,
            credential_ref=payload.credential_ref,
            credentials=credentials_dict,
            status=payload.status,
            description=payload.description,
            protocol_options=payload.protocol_options,
            extra_metadata=payload.extra_metadata,
        )
        return DeviceResponse.model_validate(device)
    except DeviceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except VaultError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"OpenBao credential storage error: {exc}",
        ) from exc


@router.delete(
    "/{device_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete device asset and its vault credentials",
)
async def delete_device(
    device_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    service: Annotated[DeviceService, Depends(get_device_service)],
) -> None:
    """Delete asset metadata from database and credentials from OpenBao."""
    deleted = await service.delete_device(session=session, device_id=device_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Device {device_id} not found")


@router.post(
    "/{device_id}/test-connection",
    summary="Test reachability and SSH authentication",
)
async def test_device_connection(
    device_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    service: Annotated[DeviceService, Depends(get_device_service)],
) -> dict:
    """Trigger probe to verify device connectivity and credentials."""
    try:
        return await service.test_connection(session=session, device_id=device_id)
    except DeviceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except VaultError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=f"Vault error: {exc}") from exc


@router.post(
    "/{device_id}/execute",
    response_model=DeviceExecuteResponse,
    summary="Execute remote command via gateway with rule security checks",
)
async def execute_command(
    device_id: int,
    payload: DeviceExecuteRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    service: Annotated[DeviceService, Depends(get_device_service)],
) -> DeviceExecuteResponse:
    """Dispatch remote command. Retrieves credentials JIT and evaluates security rules before execution."""
    try:
        result = await service.execute_command(
            session=session,
            device_id=device_id,
            command=payload.command,
            operator=payload.operator,
            trace_id=payload.trace_id,
            timeout=payload.timeout,
        )
        return DeviceExecuteResponse(
            status=result.status.value,
            stdout=result.stdout,
            stderr=result.stderr,
            exit_code=result.exit_code,
            duration_ms=result.duration_ms,
            raw_log_path=result.raw_log_path,
            matched_rule_id=result.extra.get("matched_rule_id"),
        )
    except DeviceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except SecurityBlockError as exc:
        verdict = exc.verdict
        rule_id = verdict.matched_rule_id if verdict else "UNKNOWN"
        reason = verdict.reason if verdict else "Security policy violation"
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": "SecurityBlockError", "rule_id": rule_id, "reason": reason},
        ) from exc
    except ApprovalRequiredError as exc:
        verdict = exc.verdict
        rule_id = verdict.matched_rule_id if verdict else "UNKNOWN"
        reason = verdict.reason if verdict else "Approval required"
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "ApprovalRequiredError", "ticket_id": exc.ticket_id, "rule_id": rule_id, "reason": reason},
        ) from exc
    except DeviceAdapterError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Device adapter error: {exc}") from exc
    except VaultError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=f"Vault credential error: {exc}") from exc
