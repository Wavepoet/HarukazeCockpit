# Tasks

## 1. Backend Real-Time Streaming & Delegation Telemetry

- [x] 1.1 In `src/backend/app/services/agent/runtime.py`, emit `event: tool_start` before dispatching any tool execution, providing `tool_name`, `arguments`, and `tool_call_id`. Verify with pytest or synthetic SSE probe.
- [x] 1.2 In `src/backend/app/services/agent/coordinator.py`, enable streaming for subagent delegation (`delegate_subagent_task`) and forward subagent tokens as `subagent_delta` frames to the active SSE generator. Verify subagent stream is non-blocking.
- [x] 1.3 Ensure `AgentRuntime` gracefully completes ReAct turns and dispatches `event: tool_result` with runtime execution duration. Verify unit tests in `tests/test_agent_runtime.py` pass.

## 2. Frontend Real-Time Chat & Contextual Drawer

- [x] 2.1 In `src/frontend/src/api/client.ts`, extend `AgentStreamCallbacks` to handle `onToolStart` and `onSubagentDelta` events. Verify type check and callback execution.
- [x] 2.2 In `src/frontend/src/stores/chatStore.ts`, support real-time tool state transitions (`running` on `tool_start` -> `completed`/`error` on `tool_result`) and track multi-agent orchestration activity flags.
- [x] 2.3 In `src/frontend/src/views/AgentCockpitView.vue`, build the inline terminal execution block with smooth spinner transitions, and implement the contextual right-side collaboration drawer toggle in the header (hidden by default, appears on orchestration).

## 3. Multi-Agent Monitor Dashboard & Live Telemetry Console

- [x] 3.1 In `src/frontend/src/views/AgentMonitorView.vue`, register the new peer sub-tab `多Agent态势大屏` (`agent-screen`) in `subTabs` alongside `workflow`, `alerts`, and `manual` without touching existing tab templates.
- [x] 3.2 Build the **Top Matrix** in `AgentMonitorView.vue` for the 4-role pipeline (`Planner` -> `Auditor` -> `Specialists` -> `Inspector`) with pulse status indicators and metrics.
- [x] 3.3 Build the **Bottom Console** in `AgentMonitorView.vue` providing a live telemetry terminal stream with role filters, auto-scroll toggle, search input, and clear/copy actions.
- [x] 3.4 Verify full frontend build via `npm run build` in `src/frontend` and confirm zero regressions in existing views.
