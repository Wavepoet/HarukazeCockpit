"""Agent ReAct Runtime: Manages iterative tool calling, streaming SSE frames, and message recursion."""

from __future__ import annotations

import json
import logging
import re
import sys
import uuid
import time
from collections.abc import AsyncGenerator
from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.rules.dry_run import DryRunRequest as RuleDryRunRequest
from app.rules.dry_run import DryRunService
from app.services.agent.coordinator import AgentCoordinator
from app.services.agent.tools import AGENT_TOOLS_SCHEMA, AgentToolDispatcher
from app.services.audit_service import AuditService
from app.services.conversation_service import ConversationService
from app.services.device_service import DeviceService
from app.services.run_service import RunService

logger = logging.getLogger(__name__)


def _extract_commands_from_markdown(text: str) -> list[str]:
    """Extract candidate command lines from markdown code blocks in text."""
    code_block_pattern = re.compile(
        r"```(?:bash|sh|cisco_ios|huawei_vrp|arista_eos|shell)?\s*\n([\s\S]*?)```",
        re.IGNORECASE,
    )
    commands: list[str] = []
    for match in code_block_pattern.finditer(text):
        block_text = match.group(1)
        for line in block_text.splitlines():
            clean = line.strip()
            if clean and not clean.startswith(("#", "!", "//", ";")):
                commands.append(clean)
    return commands


class AgentRuntime:
    """Orchestrates ReAct tool calling execution and streaming SSE generation."""

    def __init__(
        self,
        session: AsyncSession,
        dry_run_service: DryRunService | None = None,
        audit_service: AuditService | None = None,
        conv_service: ConversationService | None = None,
        device_service: DeviceService | None = None,
        run_service: RunService | None = None,
    ):
        self.session = session
        self.dry_run_service = dry_run_service or DryRunService()
        self.audit_service = audit_service or AuditService()
        self.conv_service = conv_service or ConversationService()
        self.device_service = device_service or DeviceService()
        self.run_service = run_service or RunService()

    async def stream_chat(
        self,
        active_session_id: str,
        user_message: str,
        agent_role: str,
        agent_name: str,
        target_device_name: str,
        target_category: str,
        target_platform: str,
        system_prompt: str,
        initial_messages: list[dict[str, Any]],
        endpoint: str,
        api_key: str,
        model: str,
        max_iterations: int = 12,
    ) -> AsyncGenerator[str, None]:
        """Stream chat interaction executing ReAct tool calling loops."""
        # 1. Emit meta frame immediately
        meta_data = {
            "session_id": active_session_id,
            "agent_role": agent_role,
            "agent_name": agent_name,
            "target_device": target_device_name,
        }
        yield f"event: meta\ndata: {json.dumps(meta_data, ensure_ascii=False)}\n\n"

        # 2. Check for missing API Key
        if not api_key:
            guide_msg = (
                "ℹ️ **未检测到有效的大模型 API Key**。\n\n"
                "请前往系统左侧导航栏的 **【设置 (Settings)】-> 【AI 设置】** 中，配置您的大模型 **API Endpoint**、"
                "**Model Name** 与 **API Key**（支持 DeepSeek、OpenAI、Ollama、Qwen 等任意兼容端点）。\n\n"
                "配置保存后无需重启服务，即可实时激活真正的流式 AI 智能运维推理与工具调用能力。"
            )
            try:
                await self.conv_service.append_conversation_turn(
                    session=self.session,
                    session_id=active_session_id,
                    user_content=user_message,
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

        # 3. Initialize Coordinator and Dispatcher
        coordinator = AgentCoordinator(
            session=self.session,
            endpoint=endpoint,
            api_key=api_key,
            model=model,
        )
        dispatcher = AgentToolDispatcher(
            session=self.session,
            dry_run_service=self.dry_run_service,
            device_service=self.device_service,
            run_service=self.run_service,
            coordinator_callback=coordinator.delegate,
        )

        current_messages = list(initial_messages)
        executed_tool_steps: list[dict[str, Any]] = []
        final_assistant_content_chunks: list[str] = []
        created_tickets: list[dict[str, Any]] = []

        upstream_url = f"{endpoint}/chat/completions"

        # 4. ReAct Execution Loop
        for iteration in range(max_iterations):
            iter_content_chunks: list[str] = []
            tool_calls_accumulator: dict[int, dict[str, Any]] = {}
            has_tool_calls = False

            try:
                client_cls = getattr(sys.modules.get("app.api.v1.agent"), "httpx", httpx).AsyncClient
                async with client_cls(
                    timeout=httpx.Timeout(connect=15.0, read=120.0, write=15.0, pool=15.0)
                ) as client:
                    req_payload: dict[str, Any] = {
                        "model": model,
                        "messages": current_messages,
                        "tools": AGENT_TOOLS_SCHEMA,
                        "tool_choice": "auto",
                        "stream": True,
                    }
                    async with client.stream(
                        "POST",
                        upstream_url,
                        headers={
                            "Authorization": f"Bearer {api_key}",
                            "Content-Type": "application/json",
                        },
                        json=req_payload,
                    ) as response:
                        if response.status_code != 200:
                            err_body = await response.aread()
                            err_str = err_body.decode(errors="replace")
                            err_msg = f"❌ 上游大模型 API 响应异常 (HTTP {response.status_code}): {err_str[:300]}"
                            yield f"event: delta\ndata: {json.dumps({'content': err_msg}, ensure_ascii=False)}\n\n"
                            yield f"event: done\ndata: {json.dumps({'finish_reason': 'error', 'error_message': err_msg}, ensure_ascii=False)}\n\n"
                            return

                        async for line in response.aiter_lines():
                            if not line or not line.startswith("data: "):
                                continue
                            data_str = line[6:].strip()
                            if data_str == "[DONE]":
                                break

                            try:
                                chunk_json = json.loads(data_str)
                                choice = chunk_json.get("choices", [{}])[0]
                                delta = choice.get("delta", {})

                                # Check text delta
                                delta_text = delta.get("content")
                                if delta_text:
                                    iter_content_chunks.append(delta_text)
                                    final_assistant_content_chunks.append(delta_text)
                                    yield f"event: delta\ndata: {json.dumps({'content': delta_text}, ensure_ascii=False)}\n\n"

                                # Check tool calls delta
                                delta_tool_calls = delta.get("tool_calls")
                                if delta_tool_calls:
                                    has_tool_calls = True
                                    for tc_delta in delta_tool_calls:
                                        idx = tc_delta.get("index", 0)
                                        if idx not in tool_calls_accumulator:
                                            tool_calls_accumulator[idx] = {
                                                "id": tc_delta.get("id") or f"call_{uuid.uuid4().hex[:8]}",
                                                "type": "function",
                                                "function": {
                                                    "name": tc_delta.get("function", {}).get("name", ""),
                                                    "arguments": "",
                                                },
                                            }
                                        else:
                                            if tc_delta.get("id"):
                                                tool_calls_accumulator[idx]["id"] = tc_delta["id"]
                                            if tc_delta.get("function", {}).get("name"):
                                                tool_calls_accumulator[idx]["function"]["name"] += tc_delta["function"]["name"]

                                        arg_chunk = tc_delta.get("function", {}).get("arguments", "")
                                        if arg_chunk:
                                            tool_calls_accumulator[idx]["function"]["arguments"] += arg_chunk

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

            # Reconstruct tool calls if any
            reconstructed_tool_calls: list[dict[str, Any]] = [
                tool_calls_accumulator[i] for i in sorted(tool_calls_accumulator.keys())
            ]

            # If the model called no tools, reasoning is finished!
            if not has_tool_calls or not reconstructed_tool_calls:
                break

            # Append assistant message with tool calls to context
            assistant_content = "".join(iter_content_chunks) if iter_content_chunks else None
            current_messages.append({
                "role": "assistant",
                "content": assistant_content,
                "tool_calls": reconstructed_tool_calls,
            })

            # Execute each requested tool call
            for tc in reconstructed_tool_calls:
                t_id = tc.get("id") or f"call_{uuid.uuid4().hex[:8]}"
                fn_name = tc.get("function", {}).get("name", "")
                raw_args = tc.get("function", {}).get("arguments", "{}")

                try:
                    parsed_args = json.loads(raw_args) if raw_args else {}
                except Exception:
                    parsed_args = {}

                # Emit tool call notification frames to UI (supporting both tool_start and legacy tool_call)
                tool_start_payload = {
                    "tool_name": fn_name,
                    "arguments": parsed_args,
                    "tool_call_id": t_id,
                    "status": "running",
                }
                yield f"event: tool_start\ndata: {json.dumps(tool_start_payload, ensure_ascii=False)}\n\n"
                yield f"event: tool_call\ndata: {json.dumps(tool_start_payload, ensure_ascii=False)}\n\n"

                # Execute tool function with execution timing
                start_time = time.perf_counter()
                tool_output = await dispatcher.dispatch(fn_name, parsed_args)
                duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

                # Emit tool result frame to UI
                yield f"event: tool_result\ndata: {json.dumps({'tool_name': fn_name, 'result': tool_output, 'tool_call_id': t_id, 'duration_ms': duration_ms}, ensure_ascii=False)}\n\n"

                # If this was create_change_ticket, emit ticket frame
                if fn_name == "create_change_ticket" and tool_output.get("ticket_created"):
                    ticket_meta = {
                        "trace_id": tool_output.get("trace_id"),
                        "device_id": parsed_args.get("device_id"),
                        "device_name": tool_output.get("device_name"),
                        "title": parsed_args.get("title"),
                        "commands_count": tool_output.get("commands_count"),
                        "status": tool_output.get("status"),
                    }
                    created_tickets.append(ticket_meta)
                    yield f"event: ticket\ndata: {json.dumps(ticket_meta, ensure_ascii=False)}\n\n"

                executed_tool_steps.append({
                    "name": fn_name,
                    "arguments": parsed_args,
                    "result": tool_output,
                })

                # Append tool result to context for subsequent iterations
                current_messages.append({
                    "role": "tool",
                    "tool_call_id": t_id,
                    "content": json.dumps(tool_output, ensure_ascii=False),
                })

        # 4.5. Closing Synthesis Fallback Turn
        # If the ReAct loop ended while the last message was still a tool result,
        # trigger one closing completion to allow the model to summarize or generate a change ticket.
        if current_messages and current_messages[-1].get("role") == "tool":
            try:
                client_cls = getattr(sys.modules.get("app.api.v1.agent"), "httpx", httpx).AsyncClient
                async with client_cls(
                    timeout=httpx.Timeout(connect=15.0, read=120.0, write=15.0, pool=15.0)
                ) as client:
                    closing_payload: dict[str, Any] = {
                        "model": model,
                        "messages": current_messages,
                        "tools": AGENT_TOOLS_SCHEMA,
                        "tool_choice": "auto",
                        "stream": True,
                    }
                    async with client.stream(
                        "POST",
                        upstream_url,
                        headers={
                            "Authorization": f"Bearer {api_key}",
                            "Content-Type": "application/json",
                        },
                        json=closing_payload,
                    ) as response:
                        if response.status_code == 200:
                            closing_tool_calls: dict[int, dict[str, Any]] = {}
                            async for line in response.aiter_lines():
                                if not line or not line.startswith("data: "):
                                    continue
                                data_str = line[6:].strip()
                                if data_str == "[DONE]":
                                    break
                                try:
                                    chunk_json = json.loads(data_str)
                                    choice = chunk_json.get("choices", [{}])[0]
                                    delta = choice.get("delta", {})
                                    delta_text = delta.get("content")
                                    if delta_text:
                                        final_assistant_content_chunks.append(delta_text)
                                        yield f"event: delta\ndata: {json.dumps({'content': delta_text}, ensure_ascii=False)}\n\n"
                                    delta_tc = delta.get("tool_calls")
                                    if delta_tc:
                                        for tc_d in delta_tc:
                                            idx = tc_d.get("index", 0)
                                            if idx not in closing_tool_calls:
                                                closing_tool_calls[idx] = {
                                                    "id": tc_d.get("id") or f"call_{uuid.uuid4().hex[:8]}",
                                                    "type": "function",
                                                    "function": {
                                                        "name": tc_d.get("function", {}).get("name", ""),
                                                        "arguments": "",
                                                    },
                                                }
                                            else:
                                                if tc_d.get("id"):
                                                    closing_tool_calls[idx]["id"] = tc_d["id"]
                                                if tc_d.get("function", {}).get("name"):
                                                    closing_tool_calls[idx]["function"]["name"] += tc_d["function"]["name"]
                                            arg_c = tc_d.get("function", {}).get("arguments", "")
                                            if arg_c:
                                                closing_tool_calls[idx]["function"]["arguments"] += arg_c
                                except Exception:
                                    continue

                            for c_idx in sorted(closing_tool_calls.keys()):
                                c_tc = closing_tool_calls[c_idx]
                                c_name = c_tc.get("function", {}).get("name", "")
                                c_args_raw = c_tc.get("function", {}).get("arguments", "{}")
                                try:
                                    c_args = json.loads(c_args_raw) if c_args_raw else {}
                                except Exception:
                                    c_args = {}
                                c_id = c_tc.get("id", f"call_{uuid.uuid4().hex[:8]}")
                                yield f"event: tool_call\ndata: {json.dumps({'tool_name': c_name, 'arguments': c_args, 'tool_call_id': c_id}, ensure_ascii=False)}\n\n"
                                c_output = await dispatcher.dispatch(c_name, c_args)
                                yield f"event: tool_result\ndata: {json.dumps({'tool_name': c_name, 'result': c_output, 'tool_call_id': c_id}, ensure_ascii=False)}\n\n"
                                if c_name == "create_change_ticket" and c_output.get("success"):
                                    c_meta = {
                                        "trace_id": c_output.get("trace_id"),
                                        "device_id": c_args.get("device_id"),
                                        "device_name": c_output.get("device_name"),
                                        "title": c_args.get("title"),
                                        "commands_count": c_output.get("commands_count"),
                                        "status": c_output.get("status"),
                                    }
                                    created_tickets.append(c_meta)
                                    yield f"event: ticket\ndata: {json.dumps(c_meta, ensure_ascii=False)}\n\n"
                                executed_tool_steps.append({
                                    "name": c_name,
                                    "arguments": c_args,
                                    "result": c_output,
                                })
            except Exception as closing_exc:
                logger.warning("Failed in closing synthesis turn: %s", closing_exc)

        # 5. Security Rule Engine Evaluation on Generated Commands (for gate compatibility)
        full_output = "".join(final_assistant_content_chunks)
        candidate_commands = _extract_commands_from_markdown(full_output)

        overall_gate: dict[str, Any] | None = None
        for cmd in candidate_commands:
            sim_req = RuleDryRunRequest(
                command=cmd,
                category=target_category,
                platform=target_platform,
            )
            sim_res = self.dry_run_service.simulate(sim_req)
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
            await self.audit_service.record_audit_event(
                session=self.session,
                operator="WebConsole",
                command=f"[{agent_name} 对话交互] {user_message[:200]}",
                judgment_action=overall_gate["verdict"] if overall_gate else "ALLOW",
                matched_rule_id=overall_gate["matched_rule"] if overall_gate else None,
                output_snippet=full_output[:500] if full_output else None,
            )
            await self.session.commit()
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
            if candidate_commands:
                extra_meta["codeBlock"] = {
                    "title": f"建议排障指令 ({target_platform})",
                    "code": "\n".join(candidate_commands),
                    "sha": f"sha256:{uuid.uuid4().hex[:12]}",
                }
            if executed_tool_steps:
                extra_meta["toolSteps"] = executed_tool_steps
            if created_tickets:
                extra_meta["tickets"] = created_tickets

            await self.conv_service.append_conversation_turn(
                session=self.session,
                session_id=active_session_id,
                user_content=user_message,
                assistant_content=full_output,
                extra_metadata=extra_meta,
            )
        except Exception as persist_err:
            logger.error("Failed to persist conversation turn: %s", persist_err)

        # 8. Terminal event
        yield f"event: done\ndata: {json.dumps({'finish_reason': 'stop'}, ensure_ascii=False)}\n\n"
