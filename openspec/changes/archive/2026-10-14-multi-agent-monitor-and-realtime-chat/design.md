# Design: Multi-Agent Monitor Dashboard & Real-Time Chat Telemetry

## Context

See `proposal.md` for background and motivation.
Currently, `AgentRuntime` streams LLM delta tokens but handles tool execution synchronously within the ReAct iteration loop. When the coordinator invokes `delegate_subagent_task`, it executes an unstreamed `httpx.post` request. Meanwhile, the UI in `AgentCockpitView` and `chatStore` waits for `tool_result` before mounting the command result, creating a perceptual bottleneck. In `AgentMonitorView`, three sub-tabs exist (`workflow`, `alerts`, `manual`) but lack an end-to-end multi-agent orchestration perspective or live agent reasoning log console.

## Goals / Non-Goals

**Goals:**
- Provide zero-lag perceptual feedback during tool execution via fine-grained SSE frames (`tool_start` -> `tool_result`).
- Stream subagent delegation reasoning progress in real-time.
- Embed interactive command terminal blocks directly in the chat stream with instant status transitions.
- Introduce an unobtrusive right-side multi-agent stage drawer in `AgentCockpitView` triggered only during active orchestration.
- Build a brand-new peer sub-tab `多Agent态势大屏` (`agent-screen`) in `AgentMonitorView` without altering existing sub-tabs (`workflow`, `alerts`, `manual`).
- Provide an industrial-grade Live Telemetry Console in the new screen supporting role filters (Planner, Auditor, Specialist Host/Net, Inspector).

**Non-Goals:**
- Modifying or refactoring existing Temporal Saga workflow structures in `AgentMonitorView` (`workflow`, `alerts`, `manual` tabs remain 100% untouched).
- Replacing the existing SSE protocol with WebSocket.
- Modifying existing security rule arbitration engine logic in `RuleEngine`.

## Decisions

### 1. Fine-Grained SSE Protocol Extension
- **Decision**: Introduce `event: tool_start` and `event: subagent_delta` into the existing SSE transport.
- **Rationale**: SSE is natively supported by modern browsers, firewall-friendly, and already integrated into `client.ts` (`fetch` + `ReadableStream`). Adding event names avoids protocol migration costs.
- **Alternatives Considered**:
  - *WebSocket*: Overkill for single-direction server push and introduces connection lifecycle complexity.
  - *Polling*: Introduces latency and high query overhead.

### 2. Contextual Chat Drawer Trigger
- **Decision**: In `AgentCockpitView`, keep the collaboration drawer closed and hide the trigger button by default. When an orchestration event is received (or `agentMode === 'dual'` and subagent delegation occurs), dynamically render a glowing badge button in the chat header to open the right-side timeline drawer.
- **Rationale**: Prevents visual clutter during standard single-device/simple Q&A turns while making collaborative intelligence readily accessible when triggered.

### 3. Non-Intrusive Peer Tab in AgentMonitorView
- **Decision**: Add `agent-screen` as a 4th item in `subTabs` in `AgentMonitorView.vue`. Encapsulate the matrix and telemetry console in dedicated sub-components or clean template branches.
- **Rationale**: Strictly preserves existing code integrity and eliminates regression risks in `workflow` (Saga timeline), `alerts` (security blocks), and `manual` (approval gates).

```
+-----------------------------------------------------------------------------------------+
|                               AgentMonitorView Architecture                             |
+-----------------------------------------------------------------------------------------+
| SubTabs: [ 流程界面 (workflow) ] [ 警告界面 (alerts) ] [ 人工修改 (manual) ] [ ⭐ 态势大屏 ] |
|                                                                                         |
| When activeSubTab === 'agent-screen':                                                   |
| ┌─────────────────────────────────────────────────────────────────────────────────────┐ |
| │ Multi-Agent Collaboration Matrix (Planner -> Auditor -> Specialists -> Inspector)   │ |
| └─────────────────────────────────────────────────────────────────────────────────────┘ |
| ┌─────────────────────────────────────────────────────────────────────────────────────┐ |
| │ Live Telemetry Console (Filterable by role, auto-scrolling terminal logs, search)   │ |
| └─────────────────────────────────────────────────────────────────────────────────────┘ |
+-----------------------------------------------------------------------------------------+
```

## Risks / Trade-offs

- **[Risk] High-frequency SSE chunks causing Vue DOM re-render lag**
  - *Mitigation*: Throttle text delta updates to requestAnimationFrame (RAF) or batch deltas within 30ms in `chatStore`.
- **[Risk] Subagent stream timeout on slow LLM models**
  - *Mitigation*: Maintain keep-alive comments or ping events in SSE streams, ensuring timeouts are set to at least 120s with explicit error handling.
