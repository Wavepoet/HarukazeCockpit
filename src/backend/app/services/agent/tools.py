"""Agent Tool Registry: Standard OpenAI tool schemas and execution dispatchers."""

from __future__ import annotations

import json
import logging
from typing import Any, Callable, Coroutine
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.device import DeviceAsset
from app.rules.dry_run import DryRunRequest, DryRunService
from app.services.device_service import DeviceService
from app.services.run_service import RunService
from app.services.snapshot.collector import SnapshotCollectorService, SnapshotPhase

logger = logging.getLogger(__name__)


# Standard OpenAI Function Calling Tool Schemas
AGENT_TOOLS_SCHEMA: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "query_devices",
            "description": "查询受管基础设施资产列表，获取设备ID、名称、IP地址、平台（linux/cisco_ios等）、类别（server/network）与在线状态。",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "enum": ["server", "network"],
                        "description": "按设备类别过滤（server 主机服务器，network 网络设备）",
                    },
                    "platform": {
                        "type": "string",
                        "description": "按平台过滤，如 linux, cisco_ios, huawei_vrp, arista_eos",
                    },
                    "status": {
                        "type": "string",
                        "enum": ["online", "unreachable", "offline"],
                        "description": "按在线状态过滤",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "execute_diagnostic_cmd",
            "description": "在指定的受管设备上执行只读排障诊断命令（如 docker network ls, ip addr, show ip bgp summary 等）并返回输出结果。注意：本工具受安全防线保护，任何会修改状态的写操作或高危指令都将被拦截，并要求创建工单。",
            "parameters": {
                "type": "object",
                "properties": {
                    "device_id": {
                        "type": "integer",
                        "description": "目标受管设备ID",
                    },
                    "command": {
                        "type": "string",
                        "description": "待执行的只读诊断命令字符串",
                    },
                },
                "required": ["device_id", "command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "collect_device_snapshot",
            "description": "采集目标设备的当前配置与健康基线快照（接口状态、路由表、配置文件），计算SHA-256指纹以备比对。",
            "parameters": {
                "type": "object",
                "properties": {
                    "device_id": {
                        "type": "integer",
                        "description": "目标受管设备ID",
                    },
                },
                "required": ["device_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_change_ticket",
            "description": "创建生产变更与配置下发工单。当确定了修复或变更方案时调用本工具，直接在系统数据库生成持久化 ChangeRun 记录并启动 Temporal Saga 工作流，进入人工审批队列。",
            "parameters": {
                "type": "object",
                "properties": {
                    "device_id": {
                        "type": "integer",
                        "description": "目标受管设备ID",
                    },
                    "title": {
                        "type": "string",
                        "description": "变更工单简要标题，例如：'修复 Linuxbook1 Docker 容器网络配置'",
                    },
                    "commands": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "需要在目标设备上按序执行的变更命令列表",
                    },
                    "rollback_commands": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "对应的逆向回滚操作命令列表（如无特殊命令可留空）",
                    },
                    "reason": {
                        "type": "string",
                        "description": "变更理由与风险说明",
                    },
                },
                "required": ["device_id", "title", "commands"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delegate_subagent_task",
            "description": "在双 Agent 协同模式下，主控（架构师 Agent）将具体领域的排障任务委派给专职子 Agent（服务器主机 Agent 或网络设备 Agent），并获取专业子 Agent 的诊断回显与结论。",
            "parameters": {
                "type": "object",
                "properties": {
                    "role": {
                        "type": "string",
                        "enum": ["server", "network"],
                        "description": "被委派的子 Agent 角色：server (服务器主机专员) 或 network (网络设备专员)",
                    },
                    "device_id": {
                        "type": "integer",
                        "description": "可选的目标设备ID",
                    },
                    "task_description": {
                        "type": "string",
                        "description": "详细具体的排障诊断任务描述与要求",
                    },
                },
                "required": ["role", "task_description"],
            },
        },
    },
]


class AgentToolDispatcher:
    """Dispatches tool execution calls to underlying business services."""

    def __init__(
        self,
        session: AsyncSession,
        dry_run_service: DryRunService | None = None,
        device_service: DeviceService | None = None,
        run_service: RunService | None = None,
        coordinator_callback: Callable[[str, int | None, str], Coroutine[Any, Any, dict[str, Any]]] | None = None,
    ):
        self.session = session
        self.dry_run_service = dry_run_service or DryRunService()
        self.device_service = device_service or DeviceService()
        self.run_service = run_service or RunService()
        self.coordinator_callback = coordinator_callback

    async def dispatch(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Dispatch tool call by name and return serializable dictionary response."""
        handler = getattr(self, f"_tool_{name}", None)
        if not handler:
            return {
                "success": False,
                "error": f"Tool '{name}' is not recognized or not implemented.",
            }
        try:
            return await handler(**arguments)
        except Exception as exc:
            logger.error("Error executing tool '%s': %s", name, exc, exc_info=True)
            return {
                "success": False,
                "error": f"Tool execution failed: {str(exc)}",
            }

    async def _tool_query_devices(
        self,
        category: str | None = None,
        platform: str | None = None,
        status: str | None = None,
    ) -> dict[str, Any]:
        """Query managed infrastructure devices."""
        stmt = select(DeviceAsset).order_by(DeviceAsset.name)
        if category:
            stmt = stmt.where(DeviceAsset.category == category)
        if platform:
            stmt = stmt.where(DeviceAsset.platform == platform)
        if status:
            stmt = stmt.where(DeviceAsset.status == status)

        result = await self.session.execute(stmt)
        devices = list(result.scalars().all())

        items = [
            {
                "id": d.id,
                "name": d.name,
                "category": d.category,
                "platform": d.platform,
                "ip_address": d.ip_address,
                "port": d.port,
                "protocol": getattr(d, "protocol", "ssh"),
                "status": d.status,
            }
            for d in devices
        ]
        return {
            "success": True,
            "count": len(items),
            "devices": items,
        }

    async def _tool_execute_diagnostic_cmd(
        self,
        device_id: int,
        command: str,
    ) -> dict[str, Any]:
        """Execute a read-only diagnostic command on the device with RuleEngine pre-flight."""
        # 1. Fetch target device
        device = await self.session.get(DeviceAsset, device_id)
        if not device:
            return {
                "success": False,
                "error": f"Device #{device_id} not found in database inventory.",
            }

        # 2. Pre-flight security rule evaluation
        extra_meta = device.extra_metadata or {}
        if not isinstance(extra_meta, dict):
            extra_meta = {}
        assigned_groups = extra_meta.get("rule_groups")
        extra_rules = extra_meta.get("extra_rules")

        sim_req = DryRunRequest(
            command=command,
            category=device.category,
            platform=device.platform,
            rule_groups=assigned_groups if isinstance(assigned_groups, list) else None,
            extra_rules=extra_rules if isinstance(extra_rules, list) else None,
        )
        sim_res = self.dry_run_service.simulate(sim_req)
        action_val = sim_res.action.value if hasattr(sim_res.action, "value") else str(sim_res.action)

        if action_val == "BLOCK":
            return {
                "success": False,
                "error_type": "security_block",
                "action": "BLOCK",
                "matched_rule": sim_res.matched_rule_id,
                "reason": f"命令 '{command}' 触发了硬性阻断安全规则 ({sim_res.matched_rule_id})，严禁执行！",
            }
        elif action_val == "REQUIRE_APPROVAL":
            return {
                "success": False,
                "error_type": "requires_approval",
                "action": "REQUIRE_APPROVAL",
                "matched_rule": sim_res.matched_rule_id,
                "reason": (
                    f"命令 '{command}' 会改变设备状态或属于高危敏感操作 (匹配规则: {sim_res.matched_rule_id})，"
                    "只读诊断工具禁止执行该命令！你必须调用 'create_change_ticket' 工具将其生成为生产变更工单提交审批。"
                ),
            }

        # 3. Safe read-only execution via DeviceService
        try:
            exec_res = await self.device_service.execute_command(
                session=self.session,
                device_id=device_id,
                command=command,
                operator="AI-Diagnostic",
                timeout=20.0,
            )
            # Truncate large outputs to 32KB
            stdout_clean = (exec_res.stdout or "")[:32768]
            stderr_clean = (exec_res.stderr or "")[:8192]
            return {
                "success": True,
                "device_id": device_id,
                "device_name": device.name,
                "command": command,
                "exit_code": exec_res.exit_code,
                "stdout": stdout_clean,
                "stderr": stderr_clean,
                "duration_ms": exec_res.duration_ms,
            }
        except Exception as exc:
            return {
                "success": False,
                "error": f"Device execution error on {device.name}: {str(exc)}",
            }

    async def _tool_collect_device_snapshot(
        self,
        device_id: int,
    ) -> dict[str, Any]:
        """Collect configuration and health snapshot."""
        device = await self.session.get(DeviceAsset, device_id)
        if not device:
            return {
                "success": False,
                "error": f"Device #{device_id} not found in database inventory.",
            }

        try:
            collector = SnapshotCollectorService(session=self.session)
            snap_res = await collector.collect_device_snapshot(
                device=device,
                trace_id=f"agent_snap_{device_id}",
                phase=SnapshotPhase.PRE_CHECK,
            )
            return {
                "success": True,
                "device_id": device_id,
                "device_name": device.name,
                "status": snap_res.status.value,
                "sha256": snap_res.snapshot_hash,
                "commands_count": len(snap_res.commands),
            }
        except Exception as exc:
            return {
                "success": False,
                "error": f"Snapshot collection error on {device.name}: {str(exc)}",
            }

    async def _tool_create_change_ticket(
        self,
        device_id: int,
        title: str,
        commands: list[str],
        rollback_commands: list[str] | None = None,
        reason: str | None = None,
    ) -> dict[str, Any]:
        """Create a persistent change ticket and launch Temporal Saga workflow."""
        device = await self.session.get(DeviceAsset, device_id)
        if not device:
            return {
                "success": False,
                "error": f"Device #{device_id} not found in database inventory.",
            }

        if not commands:
            return {
                "success": False,
                "error": "Commands list cannot be empty when creating a change ticket.",
            }

        try:
            run = await self.run_service.create_run(
                session=self.session,
                device_id=device_id,
                commands=commands,
                operator="AI-Architect",
                rollback_mode="snapshot" if not rollback_commands else "declarative",
                undo_commands=rollback_commands or [],
                require_pre_snapshot=True,
                require_post_snapshot=True,
            )
            return {
                "success": True,
                "ticket_created": True,
                "trace_id": run.trace_id,
                "device_id": device_id,
                "device_name": device.name,
                "title": title,
                "commands_count": len(commands),
                "status": "AWAITING_APPROVAL",
                "message": (
                    f"✓ 变更工单已成功创建！工单编号: {run.trace_id}。\n"
                    f"目标设备: {device.name}，包含 {len(commands)} 条待下发指令。\n"
                    "工作流已在 Temporal 中进入 AWAITING_APPROVAL 状态，等待运维工程师在控制台确认审批。"
                ),
            }
        except Exception as exc:
            return {
                "success": False,
                "error": f"Failed to initialize change workflow: {str(exc)}",
            }

    async def _tool_delegate_subagent_task(
        self,
        role: str,
        task_description: str,
        device_id: int | None = None,
    ) -> dict[str, Any]:
        """Delegate subtask to domain specialist subagent."""
        if not self.coordinator_callback:
            return {
                "success": False,
                "error": "Multi-agent coordinator is not configured in current execution mode.",
            }

        return await self.coordinator_callback(role, device_id, task_description)
