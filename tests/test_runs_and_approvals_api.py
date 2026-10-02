"""Unit and integration tests for change runs, approvals, and SSE streaming APIs."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from httpx import ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.v1.approvals import get_run_service as get_approvals_run_service
from app.api.v1.runs import get_run_service as get_runs_run_service
from app.db.base import Base
from app.db.session import get_db_session
from app.main import app
from app.models.device import DeviceAsset
from app.services.run_service import RunService
from app.temporal.schemas import WorkflowStatus, WorkflowStatusView


@asynccontextmanager
async def init_test_db() -> AsyncGenerator[async_sessionmaker[AsyncSession], None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    yield session_factory
    await engine.dispose()


@pytest.mark.asyncio
async def test_runs_and_approvals_api_lifecycle():
    async with init_test_db() as session_factory:
        # Pre-seed a DeviceAsset
        async with session_factory() as session:
            device = DeviceAsset(
                name="srv-db-01",
                ip_address="192.168.1.50",
                port=22,
                category="server",
                platform="ubuntu",
                auth_type="password",
                credential_ref="secret/devices/srv-db-01",
                description="Database Primary Node",
            )
            session.add(device)
            await session.commit()
            await session.refresh(device)
            device_id = device.id

        # Setup mock Temporal Client and Workflow Handle
        mock_temporal_client = MagicMock()
        mock_handle = MagicMock()
        mock_temporal_client.start_workflow = AsyncMock(return_value=mock_handle)
        mock_handle.signal = AsyncMock(return_value=None)
        mock_temporal_client.get_workflow_handle = MagicMock(return_value=mock_handle)

        run_service = RunService(temporal_client=mock_temporal_client)

        async def override_get_db():
            async with session_factory() as session:
                try:
                    yield session
                    await session.commit()
                except Exception:
                    await session.rollback()
                    raise

        app.dependency_overrides[get_db_session] = override_get_db
        app.dependency_overrides[get_runs_run_service] = lambda: run_service
        app.dependency_overrides[get_approvals_run_service] = lambda: run_service

        transport = ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            # 1. POST /api/v1/runs with non-existent device -> 404
            bad_payload = {
                "device_id": 9999,
                "commands": ["uptime"],
                "operator": "alice",
            }
            res_bad = await client.post("/api/v1/runs", json=bad_payload)
            assert res_bad.status_code == 404
            assert "not found" in res_bad.json()["detail"].lower()

            # 2. POST /api/v1/runs valid creation -> 202 Accepted + Location header
            create_payload = {
                "device_id": device_id,
                "commands": ["apt-get update -y", "systemctl restart nginx"],
                "operator": "admin",
                "rollback_mode": "snapshot",
                "undo_commands": ["systemctl stop nginx"],
                "require_pre_snapshot": True,
                "require_post_snapshot": True,
            }
            res_create = await client.post("/api/v1/runs", json=create_payload)
            assert res_create.status_code == 202
            run_data = res_create.json()
            assert run_data["trace_id"].startswith("run_")
            assert run_data["status"] == "INIT"
            assert run_data["commands_count"] == 2
            trace_id = run_data["trace_id"]
            assert res_create.headers["Location"] == f"/api/v1/runs/{trace_id}"
            mock_temporal_client.start_workflow.assert_called_once()

            # 3. GET /api/v1/runs -> list runs
            res_list = await client.get("/api/v1/runs")
            assert res_list.status_code == 200
            list_data = res_list.json()
            assert list_data["total"] == 1
            assert list_data["items"][0]["trace_id"] == trace_id

            # 4. GET /api/v1/runs/{trace_id} -> single run
            res_single = await client.get(f"/api/v1/runs/{trace_id}")
            assert res_single.status_code == 200
            single_data = res_single.json()
            assert single_data["trace_id"] == trace_id
            assert single_data["operator"] == "admin"

            # 5. GET /api/v1/runs/{invalid_id} -> 404
            res_not_found = await client.get("/api/v1/runs/non_existent_trace_id")
            assert res_not_found.status_code == 404

            # 6. Test Pending Approvals
            # Initially, status is INIT, so pending approvals should be 0
            res_pending_empty = await client.get("/api/v1/approvals/pending")
            assert res_pending_empty.status_code == 200
            assert res_pending_empty.json()["total"] == 0

            # Manually update run status to AWAITING_APPROVAL to test approvals endpoint
            async with session_factory() as session:
                run_obj = await run_service.get_run(session, trace_id)
                run_obj.status = "AWAITING_APPROVAL"
                run_obj.current_step = "awaiting_approval"
                await session.commit()

            res_pending = await client.get("/api/v1/approvals/pending")
            assert res_pending.status_code == 200
            assert res_pending.json()["total"] == 1
            assert res_pending.json()["items"][0]["trace_id"] == trace_id

            # 7. POST /api/v1/approvals/{trace_id}/decision -> APPROVED
            approval_payload = {
                "decision": "APPROVED",
                "approver": "sec_lead",
                "reason": "Approved maintenance window execution",
            }
            res_approve = await client.post(f"/api/v1/approvals/{trace_id}/decision", json=approval_payload)
            assert res_approve.status_code == 200
            approved_run = res_approve.json()
            assert approved_run["current_step"] == "approved_by_operator"
            mock_handle.signal.assert_called_once()

            # 8. POST /api/v1/runs/{trace_id}/rollback-confirm -> confirmed=True
            rollback_payload = {
                "confirmed": True,
                "operator": "oncall_engineer",
                "reason": "Post check verification failed, rolling back",
            }
            res_rollback = await client.post(f"/api/v1/runs/{trace_id}/rollback-confirm", json=rollback_payload)
            assert res_rollback.status_code == 200
            assert res_rollback.json()["current_step"] == "rollback_confirmed"

        # Cleanup overrides
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_run_sse_progress_stream():
    """Verify GET /api/v1/runs/{trace_id}/events streams SSE progress events."""
    mock_temporal_client = MagicMock()
    mock_handle = MagicMock()
    mock_temporal_client.get_workflow_handle = MagicMock(return_value=mock_handle)

    # First query: EXECUTING, 50%
    # Second query: COMPLETED, 100% (terminal)
    query_results = [
        WorkflowStatusView(
            trace_id="run_test_stream_123",
            status=WorkflowStatus.EXECUTING,
            current_step="execute_commands",
            progress=50,
        ),
        WorkflowStatusView(
            trace_id="run_test_stream_123",
            status=WorkflowStatus.COMPLETED,
            current_step="completed",
            progress=100,
        ),
    ]

    async def mock_query(query_type):
        if query_results:
            return query_results.pop(0)
        return WorkflowStatusView(
            trace_id="run_test_stream_123",
            status=WorkflowStatus.COMPLETED,
            current_step="completed",
            progress=100,
        )

    mock_handle.query = AsyncMock(side_effect=mock_query)

    with patch("app.api.v1.runs.get_temporal_client", AsyncMock(return_value=mock_temporal_client)):
        transport = ASGITransport(app=app)
        async with (
            httpx.AsyncClient(transport=transport, base_url="http://testserver") as client,
            client.stream("GET", "/api/v1/runs/run_test_stream_123/events?timeout_seconds=5") as response,
        ):
            assert response.status_code == 200
            assert "text/event-stream" in response.headers["content-type"]

            lines: list[str] = []
            async for chunk in response.aiter_text():
                lines.append(chunk)

            combined_output = "".join(lines)
            assert "event: progress" in combined_output
            assert "event: finish" in combined_output
            assert '"status": "EXECUTING"' in combined_output
            assert '"status": "COMPLETED"' in combined_output


@pytest.mark.asyncio
async def test_run_sse_progress_error_handling():
    """Verify SSE error event when client fails to attach to workflow."""
    with patch("app.api.v1.runs.get_temporal_client", AsyncMock(side_effect=RuntimeError("Temporal connection refused"))):
        transport = ASGITransport(app=app)
        async with (
            httpx.AsyncClient(transport=transport, base_url="http://testserver") as client,
            client.stream("GET", "/api/v1/runs/run_error_test/events") as response,
        ):
            assert response.status_code == 200
            lines: list[str] = []
            async for chunk in response.aiter_text():
                lines.append(chunk)

            combined_output = "".join(lines)
            assert "event: error" in combined_output
            assert "Temporal connection refused" in combined_output
