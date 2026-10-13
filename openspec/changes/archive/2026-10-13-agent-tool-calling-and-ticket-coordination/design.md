# Design

## Context

See [proposal.md](file:///home/qyc/Dev/AI/hzrukazeCockpit/openspec/changes/agent-tool-calling-and-ticket-coordination/proposal.md) for motivation and problem background.

hzrukazeCockpit already features an asynchronous device adapter layer (`app.adapters`), a zero-trust credential vault (`app.services.vault`), a rule engine (`app.rules.dry_run`), and a Temporal Saga workflow orchestrator (`app.services.run_service.RunService`). However, `app.api.v1.agent.py` currently bypasses these capabilities during chat interactions, streaming tokens without passing OpenAI-compatible `tools` schemas and lacking a ReAct execution loop.

## Goals / Non-Goals

**Goals:**
- Provide a robust ReAct tool-calling loop in `app.services.agent.runtime` supporting standard OpenAI/DeepSeek function calling.
- Equip the Agent with read-only device inspection tools (`query_devices`, `execute_diagnostic_cmd`, `collect_device_snapshot`) guarded by `RuleEngine`.
- Enable the Agent to generate real change tickets via `create_change_ticket`, persisting `ChangeRun` records and initiating Temporal `DeviceChangeWorkflow` in `AWAITING_APPROVAL` status.
- Implement the `AgentCoordinator` protocol allowing the Architect Agent to delegate subtasks to Server and Network Specialist sub-agents.
- Enhance the Web Cockpit UI (`AgentCockpitView.vue`) to render real-time tool execution progress and interactive ticket cards.

**Non-Goals:**
- Allowing the Agent to execute non-read-only state-mutating commands directly via chat tools without human operator approval (all mutations must pass through Temporal change tickets).
- Implementing an arbitrary third-party agent framework (e.g. LangChain or AutoGen); the implementation adheres strictly to hzrukazeCockpit's native asynchronous architecture.

## Decisions

### 1. Native Asynchronous ReAct Loop vs External Framework
- **Decision**: Build a lightweight native asynchronous ReAct loop inside `app.services.agent.runtime.AgentRuntime` using `httpx.AsyncClient`.
- **Rationale**: External frameworks introduce heavy dependencies, opinionated abstractions, and context bloat. A native runtime integrates seamlessly with FastAPI SSE streaming, SQLAlchemy sessions, and Temporal clients.
- **Alternatives Considered**:
  - *LangChain / LangGraph*: High dependency overhead, complex custom transport adaptation for SSE.
  - *Single-turn tool calling without loop*: Fails multi-step diagnostics where the Agent must inspect before formulating a plan.

### 2. Dual-Barrier Tool Security Isolation
- **Decision**: Every command submitted to `execute_diagnostic_cmd` must pass through `DryRunService.simulate()`.
- **Rationale**: Protects target infrastructure against prompt injections and hallucinations. Commands with `BLOCK` or `REQUIRE_APPROVAL` (such as `reboot`, `rm`, `config t`, `systemctl restart`) are immediately rejected by the tool itself, forcing the Agent to channel mutating commands into `create_change_ticket`.
- **Alternatives Considered**:
  - *Trusting system prompts to restrict mutating commands*: Unreliable; vulnerable to jailbreaks.

### 3. Change Ticket Creation Architecture
- **Decision**: `create_change_ticket` calls `RunService.create_run()`, which creates a `ChangeRun` record in PostgreSQL with status `INIT` and kicks off `DeviceChangeWorkflow` on Temporal Server.
- **Rationale**: Reuses the entire Temporal Saga infrastructure (pre-snapshot, rule check, approval waiting, idempotent compensation). The frontend `AgentCockpitView` and `AgentMonitorView` share the same source of truth.
- **Alternatives Considered**:
  - *Creating chat-only approval gates*: The previous prototype created disconnected `gate-appr-*` IDs that never triggered actual device executions upon operator approval.

### 4. Coordinator Delegation Protocol in Dual-Agent Mode
- **Decision**: In Dual-Agent mode, the primary entry session acts as the Master/Architect Agent. When domain-specific depth is needed, it calls `delegate_subagent_task(role, device_id, task_description)`.
- **Rationale**: Directly satisfies the architectural blueprint in `docs/markdown/agent协作与模式切换/01-模式与职责.md` and `02-双Agent协作.md`. The Coordinator executes the sub-agent with domain skills and returns structured findings back to the Architect.
- **Alternatives Considered**:
  - *Parallel blind broadcasting*: Wastes token budget and lacks coordinated diagnosis.

## Risks / Trade-offs

- **[Risk] Recursive Tool Calling Loop runaway** → **Mitigation**: Impose a hard recursion limit of `max_iterations = 5` per user query. If reached, the runtime terminates the tool loop and requests human operator clarification.
- **[Risk] Long-running diagnostic command blocks SSE stream** → **Mitigation**: Set a strict 15-second timeout on device diagnostic executions via `DeviceAdapter.execute()`. Emit heartbeat or intermediate tool-progress SSE frames.
- **[Risk] Upstream LLM lacks function-calling support** → **Mitigation**: If the model provider rejects the `tools` parameter or returns an error, the runtime degrades gracefully to text-only mode and notifies the operator.

## Migration Plan

1. Backend modules introduced in `src/backend/app/services/agent/` (`tools.py`, `runtime.py`, `coordinator.py`).
2. `src/backend/app/api/v1/agent.py` refactored to delegate streaming execution to `AgentRuntime`.
3. Frontend `client.ts`, `chatStore.ts`, and `AgentCockpitView.vue` updated with new SSE event listeners and UI cards.
4. Backward compatibility preserved: existing `meta`, `delta`, `gate`, and `done` SSE events remain functional; `tool_call`, `tool_result`, and `ticket` are additive events.
