# Tasks

## 1. Tool Registry and Core Function Implementations

- [x] 1.1 Create `src/backend/app/services/agent/tools.py` declaring standard JSON schemas and async handlers for `query_devices`, `execute_diagnostic_cmd`, `collect_device_snapshot`, `create_change_ticket`, and `delegate_subagent_task`, verifying schema serialization.
- [x] 1.2 Implement pre-flight security evaluation in `execute_diagnostic_cmd` using `DryRunService`, verifying that mutating or dangerous commands (`BLOCK` / `REQUIRE_APPROVAL`) are rejected and instructed to create tickets.
- [x] 1.3 Connect `create_change_ticket` to `RunService.create_run()`, verifying that a `ChangeRun` record is created in PostgreSQL and the Temporal `DeviceChangeWorkflow` is started in `AWAITING_APPROVAL` status.

## 2. ReAct Execution Runtime and Coordinator

- [x] 2.1 Implement `src/backend/app/services/agent/runtime.py` managing the asynchronous ReAct loop, chunked `tool_calls` parsing, tool execution dispatch, message context recursion, and maximum iteration bounds.
- [x] 2.2 Implement `src/backend/app/services/agent/coordinator.py` managing the Coordinator protocol for Dual-Agent mode, dispatching domain-specific subtasks to Server and Network specialist agent prompts.
- [x] 2.3 Refactor `src/backend/app/api/v1/agent.py` to delegate streaming chat requests to `AgentRuntime` and emit `tool_call`, `tool_result`, `ticket`, and `gate` SSE event frames.

## 3. Frontend Cockpit Integration

- [x] 3.1 Update `src/frontend/src/api/client.ts` and `src/frontend/src/stores/chatStore.ts` to support `tool_call`, `tool_result`, and `ticket` events in `streamAgentChat` and update chat message models.
- [x] 3.2 Update `src/frontend/src/views/AgentCockpitView.vue` to render interactive collapsible tool execution cards with command stdout views and verified change ticket cards with workflow navigation.
- [x] 3.3 Execute `npm run build` in `src/frontend` and verify error-free TypeScript compilation.

## 4. Automated Testing and End-to-End Verification

- [x] 4.1 Create `tests/test_agent_tools_and_runtime.py` covering tool registry validation, rule pre-flight interception, ticket creation with `RunService`, and mock ReAct stream cycles.
- [x] 4.2 Run the full test suite (`pytest tests/ -v`) and verify 100% passing tests.
