# Proposal

## Why

Currently, the AI Agent in HarukazeCockpit operates purely as a text-generating conversational proxy (`POST /api/v1/agent/chat`). When an operator queries device status or requests infrastructure remediation, the Agent outputs passive Markdown shell commands and asks the human operator to manually run them on target machines and paste outputs back. It cannot execute diagnostic commands, cannot call backend tools, cannot generate persistent change tickets (`ChangeRun` linked to Temporal Saga workflows), and cannot coordinate or delegate tasks between the Server and Network Specialist Agents.

This change aligns HarukazeCockpit with its architectural blueprint in `docs/` (`流程图.dio`, `架构图-2.dio`, and `agent协作与模式切换/`), empowering the Master/Architect Agent with an active ReAct tool-calling loop, read-only device diagnostic tools, real change ticket generation via `RunService`, and multi-agent coordination.

## What Changes

- **Agent ReAct Tool Calling Loop**: Upgrade the backend agent runtime to support standard OpenAI Function Calling / Tool Use protocols. Enable recursive tool execution cycles: LLM prompt -> tool call detection -> local secure execution -> tool result injection -> next LLM reasoning step -> final stream completion.
- **Device Read-Only Diagnostic Tools**: Implement safe, read-only diagnostic tools (`query_devices`, `execute_diagnostic_cmd`, `collect_device_snapshot`) utilizing existing `DeviceAdapter` implementations, guarded by `RuleEngine` to strictly prevent unapproved write operations during conversational diagnostics.
- **Real Change Ticket Generation (`create_change_ticket`)**: Wire `RunService.create_run()` directly into the Agent toolset. When the Agent establishes a remediation plan, it calls the tool to persist a real `ChangeRun` record in PostgreSQL with a unique `trace_id` and starts the Temporal `DeviceChangeWorkflow`, putting the change into the real approval queue.
- **Architect Coordinator & Multi-Agent Delegation**: Implement the Coordinator pattern for Dual-Agent mode. The Master/Architect Agent can delegate domain sub-tasks to the Server Agent or Network Agent via `delegate_subagent_task`, synthesizing their diagnostics into a unified solution.
- **Cockpit Tool Calling & Real Ticket UI**: Update `AgentCockpitView.vue` and `chatStore.ts` to stream and render interactive tool-calling execution cards (e.g., "Executing `docker network ls` on Linuxbook1...") and real ticket approval cards with one-click navigation to the workflow monitor.

## Capabilities

### New Capabilities
- `agent-orchestration-and-tools`: Defines the Agent ReAct runtime, tool calling registry, read-only device diagnostic tools, change ticket generation integration, and multi-agent coordinator delegation protocol.

### Modified Capabilities
- `api-and-credential-service`: Update the agent chat streaming endpoint `POST /api/v1/agent/chat` specification to stream tool-calling events (`tool_call`, `tool_result`, `ticket`) alongside token deltas and wire the ReAct execution loop.
- `web-cockpit-frontend`: Update the Agent Cockpit view specification to render dynamic tool execution progress cards and real ticket link cards tied to `ChangeRun` and Temporal approval states.

## Impact

- **Backend**:
  - `src/backend/app/api/v1/agent.py`: Upgraded to support tools in upstream LLM payloads and stream tool-calling SSE frames.
  - New modules in `src/backend/app/services/agent/`:
    - `tools.py`: Tool definitions and schema registry (`query_devices`, `execute_diagnostic_cmd`, `create_change_ticket`, `delegate_subagent_task`, `collect_device_snapshot`).
    - `runtime.py`: ReAct loop orchestrator managing LLM streaming, tool invocation, and message assembly.
    - `coordinator.py`: Multi-agent delegation controller handling Architect -> Server / Network Agent task handoffs.
- **Frontend**:
  - `src/frontend/src/views/AgentCockpitView.vue`: Enhanced message stream component supporting tool execution collapsible logs and verified ticket cards.
  - `src/frontend/src/stores/chatStore.ts` & `src/frontend/src/api/client.ts`: Extended SSE parser to handle `tool_call`, `tool_result`, and `ticket` events.
- **Dependencies**: No new external dependencies required; utilizes existing FastAPI, httpx, SQLAlchemy, and Temporal client infrastructure.
