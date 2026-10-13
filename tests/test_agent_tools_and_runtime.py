"""Unit and integration tests for Agent tool registry, dispatcher, pre-flight checks, and ReAct runtime."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.models.device import DeviceAsset
from app.rules.dry_run import DryRunResult, DryRunService
from app.rules.models import VerdictAction
from app.services.agent.coordinator import AgentCoordinator
from app.services.agent.runtime import AgentRuntime
from app.services.agent.tools import AGENT_TOOLS_SCHEMA, AgentToolDispatcher
from app.services.audit_service import AuditService
from app.services.conversation_service import ConversationService
from app.services.device_service import DeviceService
from app.services.run_service import RunService


@asynccontextmanager
async def init_test_db() -> AsyncGenerator[async_sessionmaker[AsyncSession], None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    yield session_factory
    await engine.dispose()


def test_agent_tools_schema_validity():
    """Verify standard tool registry schemas and OpenAI function calling compliance."""
    assert len(AGENT_TOOLS_SCHEMA) == 5
    tool_names = {t["function"]["name"] for t in AGENT_TOOLS_SCHEMA}
    expected_names = {
        "query_devices",
        "execute_diagnostic_cmd",
        "collect_device_snapshot",
        "create_change_ticket",
        "delegate_subagent_task",
    }
    assert tool_names == expected_names

    for tool in AGENT_TOOLS_SCHEMA:
        assert tool["type"] == "function"
        fn = tool["function"]
        assert "description" in fn
        assert "parameters" in fn
        assert fn["parameters"]["type"] == "object"
        assert "properties" in fn["parameters"]
        assert "required" in fn["parameters"]


@pytest.mark.asyncio
async def test_tool_query_devices():
    """Verify query_devices returns active devices correctly."""
    async with init_test_db() as session_factory:
        async with session_factory() as session:
            dev1 = DeviceAsset(
                name="cisco-sw-01",
                category="network",
                platform="cisco_ios",
                ip_address="192.168.1.10",
                port=22,
                credential_ref="secret/devices/1",
                status="online",
            )
            dev2 = DeviceAsset(
                name="linux-srv-01",
                category="server",
                platform="linux",
                ip_address="192.168.1.20",
                port=22,
                credential_ref="secret/devices/2",
                status="online",
            )
            session.add_all([dev1, dev2])
            await session.commit()

            dispatcher = AgentToolDispatcher(session=session)

            # Query all
            res_all = await dispatcher.dispatch("query_devices", {})
            assert res_all["count"] == 2
            assert len(res_all["devices"]) == 2

            # Query network only
            res_net = await dispatcher.dispatch("query_devices", {"category": "network"})
            assert res_net["count"] == 1
            assert res_net["devices"][0]["name"] == "cisco-sw-01"


@pytest.mark.asyncio
async def test_execute_diagnostic_cmd_safe_command():
    """Verify safe read-only command execution through dispatcher."""
    async with init_test_db() as session_factory:
        async with session_factory() as session:
            dev = DeviceAsset(
                name="cisco-sw-01",
                category="network",
                platform="cisco_ios",
                ip_address="192.168.1.10",
                port=22,
                credential_ref="secret/devices/1",
                status="online",
            )
            session.add(dev)
            await session.commit()

            mock_device_service = MagicMock(spec=DeviceService)
            mock_exec_res = MagicMock()
            mock_exec_res.stdout = "Cisco IOS Software Version 15.2"
            mock_exec_res.stderr = ""
            mock_exec_res.exit_code = 0
            mock_exec_res.duration_ms = 45.0
            mock_device_service.execute_command = AsyncMock(return_value=mock_exec_res)

            dispatcher = AgentToolDispatcher(session=session, device_service=mock_device_service)

            res = await dispatcher.dispatch(
                "execute_diagnostic_cmd",
                {"device_id": dev.id, "command": "show version"},
            )
            assert res["success"] is True
            assert "Cisco IOS Software Version 15.2" in res["stdout"]
            assert res["device_name"] == "cisco-sw-01"


@pytest.mark.asyncio
async def test_execute_diagnostic_cmd_blocked_by_preflight():
    """Verify mutating or dangerous commands are rejected by DryRunService pre-flight check."""
    async with init_test_db() as session_factory:
        async with session_factory() as session:
            dev = DeviceAsset(
                name="cisco-sw-01",
                category="network",
                platform="cisco_ios",
                ip_address="192.168.1.10",
                port=22,
                credential_ref="secret/devices/1",
                status="online",
            )
            session.add(dev)
            await session.commit()

            mock_dry_run = MagicMock(spec=DryRunService)
            mock_dry_run.simulate.return_value = DryRunResult(
                action=VerdictAction.BLOCK,
                command="shutdown",
                matched_rule_id="RULE_BLOCK_SHUTDOWN",
                risk_level="CRITICAL",
                suggested_correction=None,
                reason="Direct interface shutdown is strictly prohibited in diagnostic mode.",
            )

            dispatcher = AgentToolDispatcher(session=session, dry_run_service=mock_dry_run)

            res = await dispatcher.dispatch(
                "execute_diagnostic_cmd",
                {"device_id": dev.id, "command": "shutdown"},
            )
            assert res["success"] is False
            assert res["error_type"] == "security_block"
            assert res["action"] == "BLOCK"
            assert res["matched_rule"] == "RULE_BLOCK_SHUTDOWN"
            assert "阻断安全规则" in res["reason"]


@pytest.mark.asyncio
async def test_execute_diagnostic_cmd_requires_approval_directs_to_ticket():
    """Verify commands requiring approval are instructed to create tickets instead."""
    async with init_test_db() as session_factory:
        async with session_factory() as session:
            dev = DeviceAsset(
                name="core-router-01",
                category="network",
                platform="cisco_ios",
                ip_address="10.0.0.1",
                port=22,
                credential_ref="secret/devices/1",
                status="online",
            )
            session.add(dev)
            await session.commit()

            mock_dry_run = MagicMock(spec=DryRunService)
            mock_dry_run.simulate.return_value = DryRunResult(
                action=VerdictAction.REQUIRE_APPROVAL,
                command="router bgp 65000",
                matched_rule_id="RULE_BGP_CONFIG",
                risk_level="HIGH",
                reason="BGP routing changes require human approval.",
            )

            dispatcher = AgentToolDispatcher(session=session, dry_run_service=mock_dry_run)

            res = await dispatcher.dispatch(
                "execute_diagnostic_cmd",
                {"device_id": dev.id, "command": "router bgp 65000"},
            )
            assert res["success"] is False
            assert res["error_type"] == "requires_approval"
            assert res["action"] == "REQUIRE_APPROVAL"
            assert "create_change_ticket" in res["reason"]


@pytest.mark.asyncio
async def test_create_change_ticket_dispatch():
    """Verify create_change_ticket creates Run and triggers workflow in AWAITING_APPROVAL state."""
    async with init_test_db() as session_factory:
        async with session_factory() as session:
            dev = DeviceAsset(
                name="core-router-01",
                category="network",
                platform="cisco_ios",
                ip_address="10.0.0.1",
                port=22,
                credential_ref="secret/devices/1",
                status="online",
            )
            session.add(dev)
            await session.commit()

            mock_run_service = MagicMock(spec=RunService)
            mock_run = MagicMock()
            mock_run.trace_id = "trace-test-ticket-1234"
            mock_run.status.value = "AWAITING_APPROVAL"
            mock_run_service.create_run = AsyncMock(return_value=mock_run)

            dispatcher = AgentToolDispatcher(session=session, run_service=mock_run_service)

            res = await dispatcher.dispatch(
                "create_change_ticket",
                {
                    "device_id": dev.id,
                    "title": "更新核心路由 BGP 策略",
                    "commands": ["router bgp 65000", "neighbor 10.0.0.2 remote-as 65001"],
                    "reason": "扩展骨干链路互联",
                },
            )

            assert res["trace_id"] == "trace-test-ticket-1234"
            assert res["status"] == "AWAITING_APPROVAL"
            assert res["commands_count"] == 2
            assert "已成功创建" in res["message"]
            mock_run_service.create_run.assert_awaited_once()


@pytest.mark.asyncio
async def test_coordinator_delegation():
    """Verify Coordinator formats prompts and delegates subtasks to specialists."""
    async with init_test_db() as session_factory:
        async with session_factory() as session:
            coordinator = AgentCoordinator(
                session=session,
                endpoint="https://api.openai.com/v1",
                api_key="test-key",
                model="gpt-4o",
            )

            mock_llm_response = {
                "choices": [
                    {
                        "message": {
                            "content": "专家意见: 该网络交换机端口 CRC 错包率处于正常阈值范围。"
                        }
                    }
                ]
            }

            mock_client = MagicMock()
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = mock_llm_response
            mock_client.post = AsyncMock(return_value=mock_resp)
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=None)

            with patch("httpx.AsyncClient", return_value=mock_client):
                res = await coordinator.delegate(
                    role="network",
                    device_id=None,
                    task_description="请深入分析 Cisco 交换机端口错包原因",
                )
                assert res["specialist_name"] == "网络设备 Specialist Agent"
                assert "CRC 错包率处于正常阈值范围" in res["findings"]


@pytest.mark.asyncio
async def test_agent_runtime_react_tool_calling_cycle():
    """Verify complete ReAct loop: tool call generation, tool execution, and answer synthesis."""
    async with init_test_db() as session_factory:
        async with session_factory() as session:
            dev = DeviceAsset(
                name="cisco-sw-01",
                category="network",
                platform="cisco_ios",
                ip_address="192.168.1.10",
                port=22,
                credential_ref="secret/devices/1",
                status="online",
            )
            session.add(dev)
            await session.commit()

            runtime = AgentRuntime(
                session=session,
                device_service=DeviceService(),
                dry_run_service=DryRunService(),
                audit_service=AuditService(),
                run_service=RunService(),
                conv_service=ConversationService(),
            )

            # Turn 1 lines: Call query_devices
            turn1_lines = [
                'data: {"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "call_query_1", "type": "function", "function": {"name": "query_devices", "arguments": "{\\"category\\": \\"network\\"}"}}]}}]}',
                'data: [DONE]',
            ]

            # Turn 2 lines: Synthesize final answer
            turn2_lines = [
                'data: {"choices": [{"delta": {"content": "经过查询，当前网络中有一台 Cisco 核心交换机。"}}]}',
                'data: [DONE]',
            ]

            call_count = 0

            @asynccontextmanager
            async def mock_stream(*args, **kwargs):
                nonlocal call_count
                mock_resp = MagicMock()
                mock_resp.status_code = 200

                async def iter_lines():
                    nonlocal call_count
                    lines = turn1_lines if call_count == 1 else turn2_lines
                    for l in lines:
                        yield l

                call_count += 1
                mock_resp.aiter_lines = iter_lines
                yield mock_resp

            mock_client = MagicMock()
            mock_client.stream = mock_stream
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=None)

            events = []
            with patch("httpx.AsyncClient", return_value=mock_client):
                async for event_chunk in runtime.stream_chat(
                    active_session_id="test-session-id",
                    user_message="网络里有哪些设备？",
                    agent_role="architect",
                    agent_name="架构师 SRE 智能体",
                    target_device_name="全部受管设备",
                    target_category="all",
                    target_platform="generic",
                    system_prompt="You are an SRE Architect.",
                    initial_messages=[{"role": "user", "content": "网络里有哪些设备？"}],
                    endpoint="https://api.openai.com/v1",
                    api_key="test-key",
                    model="gpt-4o",
                ):
                    events.append(event_chunk)

            full_stream = "".join(events)
            assert "event: meta" in full_stream
            assert "event: tool_call" in full_stream
            assert "query_devices" in full_stream
            assert "event: tool_result" in full_stream
            assert "cisco-sw-01" in full_stream
            assert "event: delta" in full_stream
            assert "经过查询，当前网络中有一台 Cisco 核心交换机。" in full_stream
            assert "event: done" in full_stream
