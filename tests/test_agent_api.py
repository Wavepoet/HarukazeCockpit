"""Tests for AI Agent Chat Gateway API (POST /api/v1/agent/chat)."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from httpx import ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.v1.agent import get_dry_run_service
from app.db.base import Base
from app.db.session import get_db_session
from app.main import app
from app.models.device import DeviceAsset
from app.rules.dry_run import DryRunResult, DryRunService
from app.rules.models import VerdictAction


@asynccontextmanager
async def init_test_db() -> AsyncGenerator[async_sessionmaker[AsyncSession], None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    yield session_factory
    await engine.dispose()


@pytest.mark.asyncio
async def test_agent_chat_without_api_key():
    """Verify that omitting API Key returns guidance message without crashing."""
    async with init_test_db() as session_factory:
        async def override_get_db():
            async with session_factory() as session:
                yield session

        app.dependency_overrides[get_db_session] = override_get_db
        try:
            async with httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                res = await client.post(
                    "/api/v1/agent/chat",
                    json={
                        "message": "你好，请检查集群状态",
                        "agent_mode": "single",
                        "llm_config": {"api_key": ""},
                    },
                )
                assert res.status_code == 200
                assert "text/event-stream" in res.headers["content-type"]
                body_text = res.text
                assert "event: meta" in body_text
                assert "unified" in body_text
                assert "未检测到有效的大模型 API Key" in body_text
                assert "event: done" in body_text
        finally:
            app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_agent_chat_single_mode_streaming():
    """Verify single agent streaming chat with mock upstream LLM response."""
    async with init_test_db() as session_factory:
        async def override_get_db():
            async with session_factory() as session:
                # Seed test device
                dev = DeviceAsset(
                    name="core-sw-01",
                    category="network",
                    platform="cisco_ios",
                    ip_address="192.168.1.1",
                    port=22,
                    credential_ref="secret/devices/1",
                    status="online",
                )
                session.add(dev)
                await session.commit()
                yield session

        app.dependency_overrides[get_db_session] = override_get_db

        # Mock upstream streaming chunks
        async def mock_aiter_lines():
            yield 'data: {"choices": [{"delta": {"content": "正在为您分析"}}]}'
            yield 'data: {"choices": [{"delta": {"content": "全栈网络与服务器状态。"}}]}'
            yield "data: [DONE]"

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.aiter_lines = mock_aiter_lines

        @asynccontextmanager
        async def mock_stream(*args, **kwargs):
            yield mock_resp

        mock_client = MagicMock()
        mock_client.stream = mock_stream
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        try:
            async with httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                with patch("app.api.v1.agent.httpx.AsyncClient", return_value=mock_client):
                    res = await client.post(
                        "/api/v1/agent/chat",
                        json={
                            "message": "检查全栈链路连通性",
                            "agent_mode": "single",
                            "llm_config": {
                                "endpoint": "https://api.deepseek.com/v1",
                                "api_key": "sk-test-mock-key",
                                "model": "deepseek-chat",
                            },
                        },
                    )
                    assert res.status_code == 200
                    body_text = res.text
                    assert "event: meta" in body_text
                    assert "unified" in body_text
                    assert "全栈 SRE 智能体" in body_text
                    assert "正在为您分析" in body_text
                    assert "全栈网络与服务器状态。" in body_text
                    assert "event: done" in body_text
        finally:
            app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_agent_chat_dual_mode_network_role():
    """Verify dual agent mode routes to network role when network keywords are present."""
    async with init_test_db() as session_factory:
        async def override_get_db():
            async with session_factory() as session:
                yield session

        app.dependency_overrides[get_db_session] = override_get_db

        async def mock_aiter_lines():
            yield 'data: {"choices": [{"delta": {"content": "BGP 邻居状态正常。"}}]}'
            yield "data: [DONE]"

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.aiter_lines = mock_aiter_lines

        @asynccontextmanager
        async def mock_stream(*args, **kwargs):
            yield mock_resp

        mock_client = MagicMock()
        mock_client.stream = mock_stream
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        try:
            async with httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                with patch("app.api.v1.agent.httpx.AsyncClient", return_value=mock_client):
                    res = await client.post(
                        "/api/v1/agent/chat",
                        json={
                            "message": "请检查 Cisco 核心交换机的 BGP 宣告状态",
                            "agent_mode": "dual",
                            "llm_config": {
                                "api_key": "sk-test-key",
                            },
                        },
                    )
                    assert res.status_code == 200
                    body_text = res.text
                    assert "event: meta" in body_text
                    assert '"agent_role": "net"' in body_text
                    assert "网络设备 Agent" in body_text
                    assert "BGP 邻居状态正常。" in body_text
        finally:
            app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_agent_chat_security_gate_interception():
    """Verify high-risk command inside code block triggers gate interception event."""
    async with init_test_db() as session_factory:
        async def override_get_db():
            async with session_factory() as session:
                yield session

        mock_dry_run_service = MagicMock(spec=DryRunService)

        def mock_simulate(sim_req):
            if "rm -rf" in sim_req.command:
                return DryRunResult(
                    command=sim_req.command,
                    action=VerdictAction.BLOCK,
                    risk_level="CRITICAL",
                    matched_rule_id="RULE-BLK-01",
                    reason="Prohibited rm -rf destructive command",
                )
            return DryRunResult(
                command=sim_req.command,
                action=VerdictAction.ALLOW,
                risk_level="INFO",
                matched_rule_id=None,
            )

        mock_dry_run_service.simulate = MagicMock(side_effect=mock_simulate)

        app.dependency_overrides[get_db_session] = override_get_db
        app.dependency_overrides[get_dry_run_service] = lambda: mock_dry_run_service

        # Upstream outputs dangerous command in markdown code block
        async def mock_aiter_lines():
            yield 'data: {"choices": [{"delta": {"content": "建议执行以下命令清空配置：\\n```bash\\nrm -rf /\\n```"}}]}'
            yield "data: [DONE]"

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.aiter_lines = mock_aiter_lines

        @asynccontextmanager
        async def mock_stream(*args, **kwargs):
            yield mock_resp

        mock_client = MagicMock()
        mock_client.stream = mock_stream
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        try:
            async with httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                with patch("app.api.v1.agent.httpx.AsyncClient", return_value=mock_client):
                    res = await client.post(
                        "/api/v1/agent/chat",
                        json={
                            "message": "帮我重置机器",
                            "agent_mode": "single",
                            "llm_config": {
                                "api_key": "sk-test-key",
                            },
                        },
                    )
                    assert res.status_code == 200
                    body_text = res.text
                    assert "event: gate" in body_text
                    assert '"verdict": "BLOCK"' in body_text
                    assert "rm -rf /" in body_text
        finally:
            app.dependency_overrides.clear()
