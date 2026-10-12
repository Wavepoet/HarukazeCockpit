"""AI Agent chat controller and streaming LLM gateway with security pre-flight evaluation."""

from __future__ import annotations

import json
import logging
import os
import re
import uuid
from collections.abc import AsyncGenerator
from typing import Annotated, Any

import httpx
from fastapi import APIRouter, Depends, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.models.device import DeviceAsset
from app.rules.dry_run import DryRunRequest as RuleDryRunRequest
from app.rules.dry_run import DryRunService
from app.schemas.agent import (
    AgentChatRequest,
)
from app.services.audit_service import AuditService
from app.services.conversation_service import ConversationService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agent", tags=["agent"])


def get_dry_run_service() -> DryRunService:
    """Dependency injector for RuleEngine dry run evaluation."""
    return DryRunService()


def get_audit_service() -> AuditService:
    """Dependency injector for audit service."""
    return AuditService()


def get_conversation_service() -> ConversationService:
    """Dependency injector for conversation service."""
    return ConversationService()


def _extract_commands_from_markdown(text: str) -> list[str]:
    """Extract candidate command lines from markdown code blocks in text."""
    code_block_pattern = re.compile(r"```(?:bash|sh|cisco_ios|huawei_vrp|arista_eos|shell)?\s*\n([\s\S]*?)```", re.IGNORECASE)
    commands: list[str] = []
    for match in code_block_pattern.finditer(text):
        block_text = match.group(1)
        for line in block_text.splitlines():
            clean = line.strip()
            # Ignore comments and empty lines
            if clean and not clean.startswith(("#", "!", "//", ";")):
                commands.append(clean)
    return commands


SKILL_DEFINITIONS: dict[str, str] = {
    "bgp-inspection": (
        "【BGP 路由与对等体防漂移巡检技能 (已激活)】\n"
        "- 针对网络设备排障，必须严格比对 BGP Neighbor 状态、Established 翻动次数与 Local-Preference/MED 属性偏差；\n"
        "- 优先输出诊断命令序列：`show ip bgp summary`、`show ip bgp neighbors`、`show ip route bgp`。"
    ),
    "docker-sandbox-exec": (
        "【容器沙箱隔离预演与验证技能 (已激活)】\n"
        "- 对于具有生产风险的 Bash 脚本、iptables 修改或内核调优参数，必须在建议中明确附带 Docker 隔离沙箱预检命令（如 `docker run --rm ...`），验证语法与退出码无误后方可建议在宿主机执行。"
    ),
    "rollback-synthesis": (
        "【Saga 反向回滚指令自动合成技能 (已激活)】\n"
        "- 凡是生成会导致状态变更的命令（配置下发、服务重启、路由变更），必须在回复末尾附带严格对应的【反向回滚方案 (Rollback Recipe)】，包括网络设备 `configure replace` 撤销方案或 Linux 逆操作命令。"
    ),
    "linux-firewall-audit": (
        "【Linux 主机 iptables/nftables 策略审计技能 (已激活)】\n"
        "- 针对主机网络连通性排障，必须对比主机防火墙规则、NAT 表与实际监听端口（`ss -tulpn`）的一致性，防止安全策略误拦截。"
    ),
}


@router.post(
    "/chat",
    status_code=status.HTTP_200_OK,
    summary="Stream AI Agent chat response with asset context and security validation",
)
async def chat_with_agent(
    request: AgentChatRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    dry_run_service: Annotated[DryRunService, Depends(get_dry_run_service)],
    audit_service: Annotated[AuditService, Depends(get_audit_service)],
    conv_service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> StreamingResponse:
    """Stream chat response from configured LLM provider, injecting assets and evaluating safety."""

    # 1. Fetch managed device inventory from DB
    stmt = select(DeviceAsset).order_by(DeviceAsset.name)
    db_result = await session.execute(stmt)
    devices = list(db_result.scalars().all())

    # Ensure or create an active chat session container
    active_session, is_new = await conv_service.get_or_create_session_for_chat(
        session=session,
        session_id=request.session_id,
        initial_message=request.message,
        agent_mode=request.agent_mode,
        target_device_id=int(request.target_device_id) if request.target_device_id and str(request.target_device_id).isdigit() else None,
    )
    active_session_id = active_session.id

    # Build active device inventory text for LLM prompt
    if devices:
        devices_summary_lines = [
            f"- {d.name} (平台: {d.platform}, 类别: {d.category}, IP: {d.ip_address}:{d.port}, 状态: {d.status})"
            for d in devices
        ]
        devices_context_str = "\n".join(devices_summary_lines)
    else:
        devices_context_str = "- 当前无已注册的受管资产，请先在【连接配置 (Connection)】中纳管网络与服务器资产。"

    # 2. Determine Persona & Role
    user_text_lower = request.message.lower()
    target_device_name = "全部受管设备"
    target_platform = "linux"
    target_category = "server"

    if request.target_device_id:
        target_dev = next((d for d in devices if str(d.id) == str(request.target_device_id)), None)
        if target_dev:
            target_device_name = f"{target_dev.name} ({target_dev.platform})"
            target_platform = target_dev.platform
            target_category = target_dev.category

    if request.agent_mode == "single":
        agent_role = "unified"
        agent_name = "全栈 SRE 智能体"
        role_description = (
            "你是一个全栈基础设施 SRE 运维专家，同时精通 Linux 服务器系统底层排障（systemd、iptables、内核参数、Docker）"
            "与企业级网络设备（Cisco IOS、Huawei VRP、Arista EOS 交换机/路由器、VLAN、BGP 路由宣告与链路排障）。"
            "你能统一统筹端到端网络通信与主机健康，无需区分角色即可给出完整的根因定位与排障脚本。"
        )
    else:
        # Dual Agent mode: detect whether network or server specialist
        net_keywords = ["交换机", "路由器", "switch", "router", "cisco", "huawei", "bgp", "vlan", "ospf", "端口", "路由", "trunk", "access"]
        svr_keywords = ["服务器", "主机", "server", "linux", "ubuntu", "centos", "docker", "内存", "cpu", "磁盘", "systemd", "iptables"]

        has_explicit_net_dev = bool(request.target_device_id and target_category == "network")
        has_explicit_svr_dev = bool(request.target_device_id and target_category == "server")

        is_network = any(k in user_text_lower for k in net_keywords) or has_explicit_net_dev
        is_server = any(k in user_text_lower for k in svr_keywords) or has_explicit_svr_dev

        if is_network and not is_server:
            agent_role = "net"
            agent_name = "网络设备 Agent"
            target_category = "network"
            target_platform = "cisco_ios"
            role_description = "你专精于企业网络工程（Cisco IOS, Huawei VRP, Arista EOS），擅长 BGP 对等体、路由表一致性、VLAN 配置与链路震荡分析。"
        elif is_server and not is_network:
            agent_role = "svr"
            agent_name = "服务器主机 Agent"
            target_category = "server"
            target_platform = "linux"
            role_description = "你专精于 Linux 主机系统工程，擅长服务器性能剖析、服务进程管理、容器环境、防火墙与内核网络栈调优。"
        else:
            if is_network:
                agent_role = "net"
                agent_name = "网络设备 Agent"
                target_category = "network"
                target_platform = "cisco_ios"
                role_description = "你专精于企业网络工程（Cisco IOS, Huawei VRP, Arista EOS），擅长 BGP 对等体、路由表一致性、VLAN 配置与链路震荡分析。"
            else:
                agent_role = "svr"
                agent_name = "服务器主机 Agent"
                target_category = "server"
                target_platform = "linux"
                role_description = "你专精于 Linux 主机系统工程，擅长服务器性能剖析、服务进程管理、容器环境、防火墙与内核网络栈调优。"

    active_skills_instructions = []
    for skill_id in (request.skills or []):
        if skill_id in SKILL_DEFINITIONS:
            active_skills_instructions.append(SKILL_DEFINITIONS[skill_id])

    if active_skills_instructions:
        skills_context_str = "\n\n".join(active_skills_instructions)
        skills_prompt_section = f"\n[已挂载激活的专属运维技能包 (Active SRE Skills)]\n{skills_context_str}\n"
    else:
        skills_prompt_section = "\n[已挂载激活的专属运维技能包 (Active SRE Skills)]\n当前未启用额外专业技能包，采用通用基线 SRE 规范。\n"

    system_prompt = f"""你是 hzrukazeCockpit 智能运维驾驶舱的核心 SRE 智能体。

[身份设定与工作模式]
- 当前架构模式: {"单 Agent 全栈模式" if request.agent_mode == "single" else "双 Agent 专业协同模式"}
- 专家身份: {agent_name}
- 职责范围: {role_description}

[当前真实基础设施受管资产清单]
{devices_context_str}
{skills_prompt_section}
[输出规范与硬性安全规则]
1. 请以专业、严谨、客观的 SRE 工程师语气回答，先给出诊断分析思路，再提供具体的操作方案。
2. 凡涉及要在设备或服务器上执行的排查、配置或巡检命令，**必须且只能使用标准 Markdown 代码块包裹**，并在首行明确指明语言标签（如 ```bash 或 ```cisco_ios）。
3. 严禁臆造不存在的资产或公网 IP；优先针对上述已接入的受管真实设备。
4. 本系统接入了实时安全规则防线（RuleEngine），你生成的任何代码块命令都将经过严格预检，禁止生成未经验证的高危或不可逆破坏性指令。
"""

    # 3. Resolve upstream LLM endpoint & credentials
    endpoint = (
        (request.llm_config and request.llm_config.endpoint)
        or os.getenv("OPENAI_BASE_URL")
        or "https://api.deepseek.com/v1"
    ).rstrip("/")
    api_key = (
        (request.llm_config and request.llm_config.api_key)
        or os.getenv("OPENAI_API_KEY")
        or ""
    )
    model = (
        (request.llm_config and request.llm_config.model)
        or os.getenv("OPENAI_MODEL")
        or "deepseek-chat"
    )

    # 4. Stream generator
    async def event_stream_generator() -> AsyncGenerator[str, None]:
        # Emit meta event immediately
        meta_data = {
            "session_id": active_session_id,
            "agent_role": agent_role,
            "agent_name": agent_name,
            "target_device": target_device_name,
        }
        yield f"event: meta\ndata: {json.dumps(meta_data, ensure_ascii=False)}\n\n"

        # If no API Key is provided, guide operator clearly
        if not api_key:
            guide_msg = (
                "ℹ️ **未检测到有效的大模型 API Key**。\n\n"
                "请前往系统左侧导航栏的 **【设置 (Settings)】-> 【AI 设置】** 中，配置您的大模型 **API Endpoint**、"
                "**Model Name** 与 **API Key**（支持 DeepSeek、OpenAI、Ollama、Qwen 等任意兼容端点）。\n\n"
                "配置保存后无需重启服务，即可实时激活真正的流式 AI 智能运维推理能力。"
            )
            # Persist guide message to session
            try:
                await conv_service.append_conversation_turn(
                    session=session,
                    session_id=active_session_id,
                    user_content=request.message,
                    assistant_content=guide_msg,
                    extra_metadata={
                        "agentType": agent_role,
                        "agentName": agent_name,
                        "targetDevice": target_device_name,
                    },
                )
            except Exception as e:
                logger.warning("Failed to persist guide message: %s", e)

            yield f"event: delta\ndata: {json.dumps({'content': guide_msg}, ensure_ascii=False)}\n\n"
            yield f"event: done\ndata: {json.dumps({'finish_reason': 'stop'}, ensure_ascii=False)}\n\n"
            return

        # Prepare messages for upstream LLM using persistent session turns
        upstream_messages = await conv_service.assemble_context_messages(
            session=session,
            session_id=active_session_id,
            system_prompt=system_prompt,
            current_message=request.message,
            max_history_turns=10,
        )
        # Fallback to client-provided history if db has no turns but client passed history
        if len(upstream_messages) <= 2 and request.history:
            compat_messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
            for hist_item in request.history[-10:]:
                if hist_item.role in ("user", "assistant"):
                    compat_messages.append({"role": hist_item.role, "content": hist_item.content})
            compat_messages.append({"role": "user", "content": request.message})
            upstream_messages = compat_messages

        full_content_chunks: list[str] = []
        upstream_url = f"{endpoint}/chat/completions"

        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(connect=15.0, read=120.0, write=15.0, pool=15.0)) as client:
                async with client.stream(
                    "POST",
                    upstream_url,
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": model,
                        "messages": upstream_messages,
                        "stream": True,
                    },
                ) as response:
                    if response.status_code != 200:
                        error_body = await response.aread()
                        err_str = error_body.decode(errors="replace")
                        err_msg = f"❌ 上游大模型 API 响应异常 (HTTP {response.status_code}): {err_str[:300]}"
                        yield f"event: delta\ndata: {json.dumps({'content': err_msg}, ensure_ascii=False)}\n\n"
                        yield f"event: done\ndata: {json.dumps({'finish_reason': 'error', 'error_message': err_msg}, ensure_ascii=False)}\n\n"
                        return

                    async for line in response.aiter_lines():
                        if not line:
                            continue
                        if line.startswith("data: "):
                            data_content = line[6:].strip()
                            if data_content == "[DONE]":
                                break
                            try:
                                chunk_json = json.loads(data_content)
                                delta_text = (
                                    chunk_json.get("choices", [{}])[0]
                                    .get("delta", {})
                                    .get("content", "")
                                )
                                if delta_text:
                                    full_content_chunks.append(delta_text)
                                    yield f"event: delta\ndata: {json.dumps({'content': delta_text}, ensure_ascii=False)}\n\n"
                            except Exception:
                                continue

        except httpx.ConnectError:
            err_msg = f"❌ 无法连接到大模型端点 `{endpoint}`，请检查网络连接或 Endpoint 填写是否准确。"
            yield f"event: delta\ndata: {json.dumps({'content': err_msg}, ensure_ascii=False)}\n\n"
            yield f"event: done\ndata: {json.dumps({'finish_reason': 'error', 'error_message': err_msg}, ensure_ascii=False)}\n\n"
            return
        except Exception as exc:
            err_msg = f"❌ 调用大模型网关发生异常: {str(exc)}"
            yield f"event: delta\ndata: {json.dumps({'content': err_msg}, ensure_ascii=False)}\n\n"
            yield f"event: done\ndata: {json.dumps({'finish_reason': 'error', 'error_message': err_msg}, ensure_ascii=False)}\n\n"
            return

        # 5. Security Rule Engine Evaluation on Generated Commands
        full_output = "".join(full_content_chunks)
        candidate_commands = _extract_commands_from_markdown(full_output)

        overall_gate: dict[str, Any] | None = None
        for cmd in candidate_commands:
            sim_req = RuleDryRunRequest(
                command=cmd,
                category=target_category,
                platform=target_platform,
            )
            sim_res = dry_run_service.simulate(sim_req)
            action_val = sim_res.action.value if hasattr(sim_res.action, "value") else str(sim_res.action)

            if action_val == "BLOCK":
                overall_gate = {
                    "gate_id": f"gate-blk-{uuid.uuid4().hex[:8]}",
                    "verdict": "BLOCK",
                    "risk_level": sim_res.risk_level,
                    "matched_rule": sim_res.matched_rule_id or "CMD_BLOCK_SECURITY",
                    "command": cmd,
                }
                break
            elif action_val == "REQUIRE_APPROVAL" and (overall_gate is None or overall_gate["verdict"] != "BLOCK"):
                overall_gate = {
                    "gate_id": f"gate-appr-{uuid.uuid4().hex[:8]}",
                    "verdict": "REQUIRE_APPROVAL",
                    "risk_level": sim_res.risk_level,
                    "matched_rule": sim_res.matched_rule_id or "CMD_REQUIRE_APPROVAL",
                    "command": cmd,
                }

        if overall_gate:
            yield f"event: gate\ndata: {json.dumps(overall_gate, ensure_ascii=False)}\n\n"

        # 6. Audit Logging in Database
        try:
            await audit_service.record_audit_event(
                session=session,
                operator="WebConsole",
                command=f"[{agent_name} 对话交互] {request.message[:200]}",
                judgment_action=overall_gate["verdict"] if overall_gate else "ALLOW",
                matched_rule_id=overall_gate["matched_rule"] if overall_gate else None,
                output_snippet=full_output[:500] if full_output else None,
            )
            await session.commit()
        except Exception as audit_err:
            logger.warning("Failed to record chat audit log: %s", audit_err)

        # 7. Persist turn to chat_messages in PostgreSQL
        try:
            extra_meta: dict[str, Any] = {
                "agentType": agent_role,
                "agentName": agent_name,
                "targetDevice": target_device_name,
            }
            if overall_gate:
                extra_meta["gate"] = {
                    "id": overall_gate["gate_id"],
                    "command": overall_gate["command"],
                    "risk": overall_gate["risk_level"],
                    "rule": overall_gate["matched_rule"],
                    "verdict": overall_gate["verdict"],
                    "status": "rejected" if overall_gate["verdict"] == "BLOCK" else "pending",
                }
            candidate_cmds = _extract_commands_from_markdown(full_output)
            if candidate_cmds:
                extra_meta["codeBlock"] = {
                    "title": f"建议排障指令 ({target_platform})",
                    "code": "\n".join(candidate_cmds),
                    "sha": f"sha256:{uuid.uuid4().hex[:12]}",
                }

            await conv_service.append_conversation_turn(
                session=session,
                session_id=active_session_id,
                user_content=request.message,
                assistant_content=full_output,
                extra_metadata=extra_meta,
            )
        except Exception as persist_err:
            logger.error("Failed to persist conversation turn: %s", persist_err)

        # 8. Final completion event
        yield f"event: done\ndata: {json.dumps({'finish_reason': 'stop'}, ensure_ascii=False)}\n\n"


    return StreamingResponse(
        event_stream_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
