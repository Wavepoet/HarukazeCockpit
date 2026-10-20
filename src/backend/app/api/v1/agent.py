"""AI Agent chat controller and streaming LLM gateway with ReAct tool calling and security pre-flight evaluation."""

from __future__ import annotations

import logging
import os
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.models.device import DeviceAsset
from app.rules.dry_run import DryRunService
from app.schemas.agent import AgentChatRequest
from app.services.agent.runtime import AgentRuntime
from app.services.audit_service import AuditService
from app.services.conversation_service import ConversationService
from app.services.device_service import DeviceService
from app.services.run_service import RunService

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


def get_device_service() -> DeviceService:
    """Dependency injector for device service."""
    return DeviceService()


def get_run_service() -> RunService:
    """Dependency injector for run service."""
    return RunService()


SKILL_CATALOG: list[dict[str, Any]] = [
    {
        "id": "linux-host-diagnostics",
        "name": "Linux 主机与系统底层诊断",
        "category": "server",
        "description": "系统负载、CPU/内存/磁盘瓶颈与系统服务故障排障，执行只读探针诊断并排查系统日志。",
        "instruction": (
            "【Linux 主机与系统底层诊断技能 (已激活)】\n"
            "- 针对主机系统瓶颈与故障排障，优先使用只读探针指令确认系统负载、进程与资源状态：top -b -n 1, uptime, free -m, df -h, vmstat 1 3, iostat -xz 1 2；\n"
            "- 检查关键系统日志：journalctl -xe -n 50, dmesg -T | tail -n 50, systemctl --failed；\n"
            "- 严格禁止使用具有破坏性的排查命令，排障定性后如需重启服务或调优配置，必须通过 create_change_ticket 提交工单。"
        ),
    },
    {
        "id": "docker-container-ops",
        "name": "Docker 容器与虚拟网络治理",
        "category": "server",
        "description": "容器状态排障、日志巡检与桥接虚拟网络排查，涉及容器重建与网络清理必须提交工单审批。",
        "instruction": (
            "【Docker 容器与虚拟网络治理技能 (已激活)】\n"
            "- 针对容器异常排查，优先调用 execute_diagnostic_cmd 执行只读诊断：docker ps -a, docker logs --tail 100 <container>, docker inspect <container>, docker stats --no-stream；\n"
            "- 针对容器网络排查：docker network ls, docker network inspect <network>；\n"
            "- 严禁未经授权直接在生产环境执行 docker rm, docker rmi, docker network rm, docker system prune，涉及容器重建或网络清理必须通过 create_change_ticket 提交审批工单。"
        ),
    },
    {
        "id": "linux-firewall-audit",
        "name": "Linux 主机防火墙与策略审计",
        "category": "server",
        "description": "审计 Linux 宿主机 iptables/nftables/ufw 防火墙规则链、NAT 转换与监听端口一致性，严禁直接清空策略。",
        "instruction": (
            "【Linux 主机 iptables/nftables 策略审计技能 (已激活)】\n"
            "- 针对主机网络连通性排障，必须先调用 execute_diagnostic_cmd 获取主机防火墙规则、NAT 表与实际监听端口（ss -tulpn, iptables -L -n -v, nft list ruleset, ufw status），防止安全策略误拦截；\n"
            "- 严禁执行 iptables -F 等清空防火墙操作，变更防火墙规则必须生成工单。"
        ),
    },
    {
        "id": "network-troubleshooter",
        "name": "网络设备全息故障排查",
        "category": "network",
        "description": "遵循 OSI 模型从物理层到路由层逐步排查交换机与路由器异常，执行状态分析与丢包定性。",
        "instruction": (
            "【网络设备全息故障排查技能 (已激活)】\n"
            "- 针对交换机与路由器网络连通性异常，遵循从物理层、链路层到网络层逐步定位原则；\n"
            "- 优先执行只读状态遥测：show interfaces status, show ip interface brief, show arp, ping, traceroute, show mac address-table；\n"
            "- 严禁未经审批关闭物理接口或擦除配置。"
        ),
    },
    {
        "id": "bgp-routing-inspection",
        "name": "BGP 路由与对等体防漂移巡检",
        "category": "network",
        "description": "实时巡检 BGP Neighbor 会话状态、翻动次数与路由属性偏差，严禁直接重启 BGP 进程或清空邻居。",
        "instruction": (
            "【BGP 路由与对等体防漂移巡检技能 (已激活)】\n"
            "- 针对网络设备 BGP 排障，必须严格比对 BGP Neighbor 状态、Established 翻动次数、Prefix 接收量与 Local-Preference/MED 属性偏差；\n"
            "- 优先调用 execute_diagnostic_cmd 执行诊断命令：show ip bgp summary, show ip bgp neighbors, show ip route bgp, show ip bgp；\n"
            "- 严禁重置核心 BGP 进程或清空邻居，相关配置调整必须通过工单发起。"
        ),
    },
    {
        "id": "network-interface-telemetry",
        "name": "网络设备接口遥测与链路状态分析",
        "category": "network",
        "description": "分析物理端口与聚合链路错包、双工模式及光模块收发光功率衰耗，识别光衰或物理层异常。",
        "instruction": (
            "【网络设备接口遥测与链路状态分析技能 (已激活)】\n"
            "- 实时采集网络端口速率、双工模式、CRC 错包（CRC / Input errors / Output drops）、光衰收发光功率（show interfaces transceiver）；\n"
            "- 发现错包与丢包激增时，先定位是光模块物理衰耗还是双工不匹配，严禁直接执行 shutdown 端口。"
        ),
    },
]

SKILL_DEFINITIONS: dict[str, str] = {item["id"]: item["instruction"] for item in SKILL_CATALOG}
# Backwards-compatible aliases
SKILL_DEFINITIONS["bgp-inspection"] = SKILL_DEFINITIONS["bgp-routing-inspection"]
SKILL_DEFINITIONS["docker-sandbox-exec"] = SKILL_DEFINITIONS["docker-container-ops"]
SKILL_DEFINITIONS["rollback-synthesis"] = (
    "【Saga 反向回滚指令自动合成技能 (已激活)】\n"
    "- 凡是调用 `create_change_ticket` 生成变更工单时，必须在 `rollback_commands` 参数中附带严格对应的【反向回滚指令】（如网络配置撤销或 Linux 逆操作命令）。"
)


@router.get(
    "/skills",
    summary="List available built-in SRE domain skills",
)
async def list_skills() -> list[dict[str, Any]]:
    """Return catalog of out-of-the-box built-in SRE domain skills."""
    return [
        {
            "id": s["id"],
            "name": s["name"],
            "category": s["category"],
            "description": s["description"],
        }
        for s in SKILL_CATALOG
    ]


@router.post(
    "/chat",
    status_code=status.HTTP_200_OK,
    summary="Stream AI Agent chat response with ReAct tool execution and security validation",
)
async def chat_with_agent(
    request: AgentChatRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    dry_run_service: Annotated[DryRunService, Depends(get_dry_run_service)],
    audit_service: Annotated[AuditService, Depends(get_audit_service)],
    conv_service: Annotated[ConversationService, Depends(get_conversation_service)],
    device_service: Annotated[DeviceService, Depends(get_device_service)],
    run_service: Annotated[RunService, Depends(get_run_service)],
) -> StreamingResponse:
    """Stream chat response with autonomous ReAct tool calling, safe diagnostics, and ticket generation."""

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
            f"- #{d.id} {d.name} (平台: {d.platform}, 类别: {d.category}, IP: {d.ip_address}:{d.port}, 协议: {getattr(d, 'protocol', 'ssh')}, 状态: {d.status})"
            for d in devices
        ]
        devices_context_str = "\n".join(devices_summary_lines)
    else:
        devices_context_str = "- 当前无已注册的受管资产，请先在【连接配置 (Connection)】中纳管网络与服务器资产。"

    # 2. Determine Persona & Role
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
            "你能统一统筹端到端网络通信与主机健康，使用提供的只读工具在真实设备上探查现场，并在确认方案后生成工单。"
        )
    else:
        agent_role = "architect"
        agent_name = "架构师 SRE 智能体"
        role_description = (
            "你是 HarukazeCockpit 平台的【架构师 SRE 主控智能体】。\n"
            "你具备全局基础设施架构视野与调度编排能力，负责接收用户的运维意图，制定整体排障与变更计划。\n"
            "你拥有丰富的工具能力：可以通过 `execute_diagnostic_cmd` 获取设备只读事实；"
            "可以通过 `delegate_subagent_task` 委派专项任务给服务器主机专家或网络设备专家；"
            "在研判出解决方案后，必须调用 `create_change_ticket` 将配置变更生成为待审批工单。"
        )

    active_skills_instructions = []
    for skill_id in (request.skills or []):
        if skill_id in SKILL_DEFINITIONS:
            active_skills_instructions.append(SKILL_DEFINITIONS[skill_id])

    for custom in (request.custom_skills or []):
        if custom.content and custom.content.strip():
            c_name = custom.name or custom.id or "自定义运维技能"
            c_desc = f"- 描述: {custom.description}\n" if custom.description else ""
            custom_instruction = (
                f"【{c_name} (自定义技能已激活)】\n"
                f"{c_desc}"
                f"- 技能操作指引与规程:\n{custom.content.strip()}"
            )
            active_skills_instructions.append(custom_instruction)

    if active_skills_instructions:
        skills_context_str = "\n\n".join(active_skills_instructions)
        skills_prompt_section = f"\n[已挂载激活的专属运维技能包 (Active SRE Skills)]\n{skills_context_str}\n"
    else:
        skills_prompt_section = "\n[已挂载激活的专属运维技能包 (Active SRE Skills)]\n当前未启用额外专业技能包，采用通用基线 SRE 规范。\n"

    system_prompt = f"""你是 HarukazeCockpit 智能运维驾驶舱的核心 SRE 智能体。

[身份设定与工作模式]
- 当前架构模式: {"单 Agent 全栈模式" if request.agent_mode == "single" else "双 Agent 专业协同模式 (主控架构师模式)"}
- 专家身份: {agent_name}
- 职责范围: {role_description}

[当前真实基础设施受管资产清单]
{devices_context_str}
{skills_prompt_section}
[可调用工具使用规范与硬性纪律]
1. **主动使用工具排查**：严禁口头要求用户“请在设备上执行命令并贴回结果”！如果你需要确认网络或服务器现状，**请立即调用 `execute_diagnostic_cmd` 工具**在受管设备上执行只读排障指令（如 `docker network ls`、`ip addr`、`ss -tulpn`、`show ip bgp summary`）。
2. **严禁只读工具下发写操作**：`execute_diagnostic_cmd` 仅允许执行只读检查命令，任何具有修改状态、写配置或破坏性的指令都会被安全规则引擎阻断。
3. **确定方案后必须创建工单**：凡涉及状态变更、服务重启、配置写入或网络清理的操作，**必须调用 `create_change_ticket` 工具**在系统内创建正式变更工单并进入 Temporal 审批流程，绝不要只输出口头文字建议！排障时应保持目标导向（通常 2~4 次关键只读指令即可定性），一旦查明待操作对象或专家已给出结论，**应当立即调用 `create_change_ticket` 发起工单**，切勿陷入无休止的冗余只读循环。
4. **多 Agent 协同分工**：在双 Agent 模式下，对于复杂的服务器或网络深度排障，你可以通过 `delegate_subagent_task` 将子任务分别委派给专职专家获取分析结论。
5. **回答风格**：严谨专业、结构清晰。调用工具前后给出简要说明，最后汇总诊断结论与后续行动（如已生成的工单号）。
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

    # 4. Prepare message context
    upstream_messages = await conv_service.assemble_context_messages(
        session=session,
        session_id=active_session_id,
        system_prompt=system_prompt,
        current_message=request.message,
        max_history_turns=10,
    )
    if len(upstream_messages) <= 2 and request.history:
        compat_messages: list[dict[str, Any]] = [{"role": "system", "content": system_prompt}]
        for hist_item in request.history[-10:]:
            if hist_item.role in ("user", "assistant"):
                compat_messages.append({"role": hist_item.role, "content": hist_item.content})
        compat_messages.append({"role": "user", "content": request.message})
        upstream_messages = compat_messages

    # 5. Instantiate AgentRuntime
    runtime = AgentRuntime(
        session=session,
        dry_run_service=dry_run_service,
        audit_service=audit_service,
        conv_service=conv_service,
        device_service=device_service,
        run_service=run_service,
    )

    return StreamingResponse(
        runtime.stream_chat(
            active_session_id=active_session_id,
            user_message=request.message,
            agent_role=agent_role,
            agent_name=agent_name,
            target_device_name=target_device_name,
            target_category=target_category,
            target_platform=target_platform,
            system_prompt=system_prompt,
            initial_messages=upstream_messages,
            endpoint=endpoint,
            api_key=api_key,
            model=model,
            max_iterations=12,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
