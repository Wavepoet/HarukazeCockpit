# Proposal: Multi-Agent Monitor Dashboard & Real-Time Chat Telemetry

## Why

Currently, operators experience significant latency perception ("black-box waiting") in AI Agent chats because command execution and subagent delegation results are buffered and emitted only upon completion. Furthermore, users lack visibility into the multi-agent orchestration lifecycle ("Planner -> Auditor -> Specialists -> Inspector"), diminishing the value perception of collaborative intelligence.

This change introduces fine-grained Server-Sent Events (SSE) streaming for real-time token/command output, adds a lightweight non-intrusive drawer in the chat interface that appears only when workflows trigger, and establishes an enterprise-grade Multi-Agent Collaboration Matrix & Live Telemetry Console as a new peer tab in the Monitoring Center without modifying existing tabs.

## What Changes

- **Real-Time Streaming Protocol**: Extend the backend SSE stream in `AgentRuntime` to broadcast fine-grained `tool_start`, `tool_result`, and `subagent_delta` streaming frames instead of blocking execution, giving instant terminal execution feedback.
- **Chat Cockpit Ergonomics**:
  - Live command terminal rendering in the chat stream that transitions smoothly from running to completed.
  - A contextual, non-intrusive drawer action button in the chat header that remains hidden by default and dynamically appears only when multi-agent collaboration flows activate, opening a right-side 4-step orchestration timeline.
- **Monitoring Center Peer Tab**: Add a brand-new peer sub-tab `多Agent态势大屏` (`agent-screen`) to `AgentMonitorView` alongside existing `workflow`, `alerts`, and `manual` tabs without altering their implementations:
  - **Top Section**: Multi-Agent Collaboration Status Matrix visualizing the 4 stages (Planner -> Auditor -> Specialist Pool -> Inspector) with dynamic pulse badges and execution telemetry.
  - **Bottom Section**: Multi-Agent Live Telemetry Console providing role-filtered logs, live auto-scrolling, search filtering, and inspection trace details.

## Capabilities

### New Capabilities
- None.

### Modified Capabilities
- `web-cockpit-frontend`: Add requirements for the real-time chat command stream rendering, contextual collaboration right-drawer trigger, and the new Multi-Agent Monitor Screen & Live Telemetry console subtab in `AgentMonitorView`.
- `agent-orchestration-and-tools`: Add requirements for fine-grained SSE streaming events (`tool_start`, `tool_result`, `subagent_stream`) and non-blocking subagent delegation telemetry.

## Impact

- **Frontend**: `src/frontend/src/views/AgentMonitorView.vue`, `src/frontend/src/views/AgentCockpitView.vue`, `src/frontend/src/stores/chatStore.ts`, `src/frontend/src/api/client.ts`.
- **Backend**: `src/backend/app/services/agent/runtime.py`, `src/backend/app/services/agent/coordinator.py`, `src/backend/app/api/v1/agent.py`.
- **APIs**: Backward-compatible extension of the `/api/v1/agent/chat` SSE protocol (additional event types `tool_start` and `subagent_delta`).
