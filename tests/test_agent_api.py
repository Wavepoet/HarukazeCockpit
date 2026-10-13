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
                    assert '"agent_role": "architect"' in body_text
                    assert "架构师 SRE 智能体" in body_text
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


@pytest.mark.asyncio
async def test_chat_sessions_crud_api():
    """Verify session CRUD endpoints (/api/v1/agent/sessions)."""
    async with init_test_db() as session_factory:
        async def override_get_db():
            async with session_factory() as session:
                yield session

        app.dependency_overrides[get_db_session] = override_get_db
        try:
            async with httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                # 1. Initially empty
                res = await client.get("/api/v1/agent/sessions")
                assert res.status_code == 200
                data = res.json()
                assert data["total"] == 0
                assert data["items"] == []

                # 2. Create session
                res_create = await client.post(
                    "/api/v1/agent/sessions",
                    json={"title": "测试运维会话", "agent_mode": "single"},
                )
                assert res_create.status_code == 201
                sess_info = res_create.json()
                sess_id = sess_info["id"]
                assert sess_info["title"] == "测试运维会话"

                # 3. Get session detail
                res_detail = await client.get(f"/api/v1/agent/sessions/{sess_id}")
                assert res_detail.status_code == 200
                detail = res_detail.json()
                assert detail["id"] == sess_id
                assert detail["messages"] == []

                # 4. Update session title
                res_patch = await client.patch(
                    f"/api/v1/agent/sessions/{sess_id}",
                    json={"title": "更新后的标题"},
                )
                assert res_patch.status_code == 200
                assert res_patch.json()["title"] == "更新后的标题"

                # 5. Delete session
                res_del = await client.delete(f"/api/v1/agent/sessions/{sess_id}")
                assert res_del.status_code == 204

                # 6. Verify 404 after delete
                res_404 = await client.get(f"/api/v1/agent/sessions/{sess_id}")
                assert res_404.status_code == 404
        finally:
            app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_agent_chat_persistence_and_auto_titling():
    """Verify that chat streaming auto-creates session, derives title, and persists messages."""
    async with init_test_db() as session_factory:
        async def override_get_db():
            async with session_factory() as session:
                yield session

        app.dependency_overrides[get_db_session] = override_get_db

        # Mock upstream
        async def mock_aiter_lines():
            yield 'data: {"choices": [{"delta": {"content": "核心交换机链路正常。"}}]}'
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
                    # Chat without session_id
                    res = await client.post(
                        "/api/v1/agent/chat",
                        json={
                            "message": "请排查核心交换机端口震荡",
                            "agent_mode": "single",
                            "llm_config": {"api_key": "sk-test"},
                        },
                    )
                    assert res.status_code == 200
                    body_text = res.text
                    assert "event: meta" in body_text
                    assert "session_id" in body_text

                    # Query sessions list
                    res_list = await client.get("/api/v1/agent/sessions")
                    assert res_list.status_code == 200
                    sessions_page = res_list.json()
                    assert sessions_page["total"] == 1
                    saved_sess = sessions_page["items"][0]
                    # Title should be auto-derived from prompt
                    assert "核心交换机" in saved_sess["title"]

                    # Query session detail
                    res_detail = await client.get(f"/api/v1/agent/sessions/{saved_sess['id']}")
                    assert res_detail.status_code == 200
                    detail = res_detail.json()
                    assert len(detail["messages"]) == 2
                    assert detail["messages"][0]["role"] == "user"
                    assert detail["messages"][0]["content"] == "请排查核心交换机端口震荡"
                    assert detail["messages"][1]["role"] == "assistant"
                    assert "核心交换机链路正常" in detail["messages"][1]["content"]
        finally:
            app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_agent_chat_with_active_skills_injection():
    """Verify that active skills are synthesized and injected into the LLM system prompt."""
    async with init_test_db() as session_factory:
        async def override_get_db():
            async with session_factory() as session:
                yield session

        app.dependency_overrides[get_db_session] = override_get_db

        captured_messages = []

        async def mock_aiter_lines():
            yield 'data: {"choices": [{"delta": {"content": "已根据挂载技能完成分析。"}}]}'
            yield "data: [DONE]"

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.aiter_lines = mock_aiter_lines

        @asynccontextmanager
        async def mock_stream(*args, **kwargs):
            if "json" in kwargs and "messages" in kwargs["json"]:
                captured_messages.extend(kwargs["json"]["messages"])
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
                            "message": "执行BGP对等体割接",
                            "agent_mode": "single",
                            "llm_config": {"api_key": "sk-test"},
                            "skills": ["bgp-inspection", "rollback-synthesis"],
                        },
                    )
                    assert res.status_code == 200
                    assert len(captured_messages) > 0
                    sys_prompt = captured_messages[0]["content"]
                    assert "【BGP 路由与对等体防漂移巡检技能 (已激活)】" in sys_prompt
                    assert "【Saga 反向回滚指令自动合成技能 (已激活)】" in sys_prompt
                    assert "show ip bgp summary" in sys_prompt
        finally:
            app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_skills_catalog_endpoint():
    """Verify GET /api/v1/agent/skills returns SRE domain skills."""
    async with httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/api/v1/agent/skills")
        assert res.status_code == 200
        skills = res.json()
        assert len(skills) >= 6
        skill_ids = [s["id"] for s in skills]
        assert "linux-host-diagnostics" in skill_ids
        assert "docker-container-ops" in skill_ids
        assert "linux-firewall-audit" in skill_ids
        assert "network-troubleshooter" in skill_ids
        assert "bgp-routing-inspection" in skill_ids
        assert "network-interface-telemetry" in skill_ids


@pytest.mark.asyncio
async def test_agent_chat_with_custom_uploaded_skills():
    """Verify that custom uploaded skills are dynamically mounted into system prompt."""
    async with init_test_db() as session_factory:
        async def override_get_db():
            async with session_factory() as session:
                yield session

        app.dependency_overrides[get_db_session] = override_get_db

        captured_messages = []

        async def mock_aiter_lines():
            yield 'data: {"choices": [{"delta": {"content": "已挂载自定义技能。"}}]}'
            yield "data: [DONE]"

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.aiter_lines = mock_aiter_lines

        @asynccontextmanager
        async def mock_stream(*args, **kwargs):
            if "json" in kwargs and "messages" in kwargs["json"]:
                captured_messages.extend(kwargs["json"]["messages"])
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
                            "message": "执行网关排障",
                            "agent_mode": "single",
                            "llm_config": {"api_key": "sk-custom"},
                            "skills": ["linux-host-diagnostics"],
                            "custom_skills": [
                                {
                                    "id": "custom-nginx-troubleshooter",
                                    "name": "Nginx 网关排障技能",
                                    "description": "排查反向代理 502/504 错误与日志审计",
                                    "content": "检查 /var/log/nginx/error.log 并执行 nginx -t 校验配置语法。",
                                }
                            ],
                        },
                    )
                    assert res.status_code == 200
                    assert len(captured_messages) > 0
                    sys_prompt = captured_messages[0]["content"]
                    assert "【Linux 主机与系统底层诊断技能 (已激活)】" in sys_prompt
                    assert "【Nginx 网关排障技能 (自定义技能已激活)】" in sys_prompt
                    assert "检查 /var/log/nginx/error.log 并执行 nginx -t 校验配置语法。" in sys_prompt
        finally:
            app.dependency_overrides.clear()



