"""Multi-Agent Coordinator: Orchestrates subtask delegation between Architect and Specialists."""

from __future__ import annotations

import json
import logging
from typing import Any
import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.device import DeviceAsset
from app.services.agent.tools import AgentToolDispatcher

logger = logging.getLogger(__name__)


class AgentCoordinator:
    """Coordinates delegation from the Master/Architect Agent to Server or Network Specialist Agents."""

    def __init__(
        self,
        session: AsyncSession,
        endpoint: str,
        api_key: str,
        model: str,
    ):
        self.session = session
        self.endpoint = endpoint.rstrip("/")
        self.api_key = api_key
        self.model = model

    async def delegate(
        self,
        role: str,
        device_id: int | None,
        task_description: str,
        stream_callback: Any | None = None,
    ) -> dict[str, Any]:
        """Execute a subtask with a domain-specialized subagent and return structured findings."""
        target_role = (role or "server").lower()
        if target_role not in ("server", "network"):
            target_role = "server"

        # Resolve target device context if specified
        target_device_str = "未限定特定设备"
        target_device_platform = "linux"
        if device_id:
            device = await self.session.get(DeviceAsset, device_id)
            if device:
                target_device_str = f"#{device.id} {device.name} (平台: {device.platform}, 类别: {device.category}, IP: {device.ip_address})"
                target_device_platform = device.platform

        if target_role == "server":
            specialist_name = "服务器主机 Specialist Agent"
            specialist_persona = (
                "你是 HarukazeCockpit 平台的【服务器主机专项运维专家】。\n"
                "你专精于 Linux 操作系统底层、服务守护进程 (systemd)、容器环境 (Docker/Podman)、"
                "网络协议栈参数 (sysctl)、iptables/nftables 防火墙策略与服务器性能瓶颈排障。\n"
                "请针对架构师指派的子任务进行深入研判，提供清晰的证据分析与具体的排障/修复建议。"
            )
        else:
            specialist_name = "网络设备 Specialist Agent"
            specialist_persona = (
                "你是 HarukazeCockpit 平台的【网络设备专项运维专家】。\n"
                "你专精于企业网络工程（Cisco IOS, Huawei VRP, Arista EOS, H3C Comware）、"
                "BGP 对等体、OSPF、VLAN/Trunk、以太网通道以及核心交换机/路由器端口排障。\n"
                "请针对架构师指派的子任务进行深入研判，提供清晰的协议诊断与配置建议。"
            )

        subagent_prompt = f"""{specialist_persona}

[指派任务信息]
- 目标设备: {target_device_str}
- 架构师任务指令: {task_description}

[输出要求]
1. 诊断与分析思路（重点指出潜在故障点或合规要求）；
2. 推荐执行的具体排查或配置指令（Markdown 代码块）；
3. 关键注意事项与风险提示。
以精炼专业的技术语言直接输出，便于架构师整合到总方案中。
"""

        upstream_messages = [
            {"role": "system", "content": subagent_prompt},
            {"role": "user", "content": f"请针对如下指令开始分析并给出你的专业结论：\n{task_description}"},
        ]

        if not self.api_key:
            return {
                "success": True,
                "role": target_role,
                "specialist_name": specialist_name,
                "findings": f"[{specialist_name}] 收到架构师任务：{task_description}。未配置 API Key，已记录排查意图。",
            }

        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(connect=15.0, read=90.0, write=15.0, pool=15.0)) as client:
                findings_text = ""
                # Check if client has stream context manager method
                if hasattr(client, "stream") and callable(client.stream):
                    try:
                        async with client.stream(
                            "POST",
                            f"{self.endpoint}/chat/completions",
                            headers={
                                "Authorization": f"Bearer {self.api_key}",
                                "Content-Type": "application/json",
                            },
                            json={
                                "model": self.model,
                                "messages": upstream_messages,
                                "stream": True,
                                "temperature": 0.2,
                            },
                        ) as resp:
                            if resp.status_code == 200:
                                findings_chunks: list[str] = []
                                async for line in resp.aiter_lines():
                                    if not line or not line.startswith("data: "):
                                        continue
                                    data_str = line[6:].strip()
                                    if data_str == "[DONE]":
                                        break
                                    try:
                                        chunk_json = json.loads(data_str)
                                        delta_content = chunk_json.get("choices", [{}])[0].get("delta", {}).get("content", "")
                                        if delta_content:
                                            findings_chunks.append(delta_content)
                                            if stream_callback:
                                                await stream_callback(delta_content, target_role, specialist_name)
                                    except Exception:
                                        continue
                                findings_text = "".join(findings_chunks)
                    except Exception as stream_err:
                        logger.debug("client.stream failed, falling back to client.post: %s", stream_err)

                # Fallback to direct client.post if stream was empty or not supported
                if not findings_text and hasattr(client, "post"):
                    resp = await client.post(
                        f"{self.endpoint}/chat/completions",
                        headers={
                            "Authorization": f"Bearer {self.api_key}",
                            "Content-Type": "application/json",
                        },
                        json={
                            "model": self.model,
                            "messages": upstream_messages,
                            "stream": False,
                            "temperature": 0.2,
                        },
                    )
                    if resp.status_code == 200:
                        body = resp.json()
                        findings_text = (
                            body.get("choices", [{}])[0]
                            .get("message", {})
                            .get("content", "")
                        )
                    else:
                        return {
                            "success": False,
                            "error": f"Specialist subagent LLM error (HTTP {resp.status_code}): {resp.text[:300]}",
                        }

                return {
                    "success": True,
                    "role": target_role,
                    "specialist_name": specialist_name,
                    "target_device": target_device_str,
                    "findings": findings_text,
                    "summary": f"{specialist_name} 已完成专业研判并回传证据给架构师。",
                }
        except Exception as exc:
            logger.error("Failed to run specialist subagent delegation: %s", exc)
            return {
                "success": False,
                "error": f"Specialist delegation failed: {str(exc)}",
            }
