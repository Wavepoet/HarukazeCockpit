# Proposal

## Why

Currently, when operators interact with the Agent Cockpit workspace, user queries are not dispatched to any real Large Language Model (LLM); instead, natural language messages are passed directly into the backend command dry-run validator (`api.dryRun`), resulting in a static, hardcoded response (`[LIVE 直连] 已通过真实 FastAPI 8000 规则预检 (ALLOW)...`) with zero LLM API invocation or token consumption. Furthermore, the frontend hardcodes "Dual Agent" ("双 Agent") across the sidebar, dashboard, and cockpit views without allowing operators to actually switch into Single Agent mode ("单 Agent 模式"), violating the dual/single agent architecture principles defined in the project design.

Now that the Mock mode has been completely eradicated and backend services are operational, implementing an authentic LLM-powered backend gateway (Option B) with dynamic Single/Dual Agent mode support will enable real AI-driven SRE operations, contextual asset awareness, streaming typewriter interactions, and deterministic security gate interception.

## What Changes

- **Backend FastAPI Agent Gateway (`POST /api/v1/agent/chat`)**:
  - Implement an asynchronous streaming endpoint in `src/backend/app/api/v1/agent.py` supporting standard Server-Sent Events (`text/event-stream`).
  - Read operator-provided LLM configuration (endpoint, API key, model name) with support for OpenAI/DeepSeek compatible `/chat/completions` protocol.
  - Dynamically construct system prompts based on selected agent mode (`single` for Unified SRE Specialist vs `dual` for Network Specialist + Host Specialist).
  - Automatically query active infrastructure assets from PostgreSQL (`DeviceAsset`) and inject live inventory context into the LLM prompt.
  - Parse candidate commands emitted in markdown blocks from LLM responses and evaluate them against `RuleEngine` (`RuleVerdict`); dynamically emit security gate events (`REQUIRE_APPROVAL` / `BLOCK`) when high-risk commands are detected.
  - Persist conversation interactions and arbitration verdicts to `audit_logs`.
  - Register the `/agent` router in `src/backend/app/api/v1/router.py`.

- **Frontend Dynamic Agent Mode & Neutral SRE Cockpit**:
  - Update `settingsStore.ts` to add reactive `agentMode` state (`"single" | "dual"`, persisted in `localStorage`).
  - Update `SettingsView.vue` to provide explicit radio/selection cards between Single Agent Mode (Unified SRE Specialist) and Dual Agent Mode (Network + Host Collaboration).
  - Refactor `CockpitSidebar.vue` to dynamically reflect agent status (`ONLINE 单核全栈` in single mode vs `ONLINE 双核协同` in dual mode).
  - Refactor `DashboardView.vue` to dynamically render the agent telemetry card (1/1 unified agent vs 2/2 dual agents).
  - Refactor `AgentCockpitView.vue` to adopt a neutral, professional identity ("AI 运维交互座舱就绪"), dynamically adapting quick tags and message identity badges to the active agent mode.
  - Refactor `chatStore.ts` to consume the backend SSE stream from `POST /api/v1/agent/chat`, streaming tokens in real time and rendering interactive gate morphing cards upon receiving gate events.

## Capabilities

### Modified Capabilities

- `api-and-credential-service`: Add requirement for `POST /api/v1/agent/chat` LLM streaming gateway with contextual asset injection, single/dual mode prompting, and inline security rule verification.
- `web-cockpit-frontend`: Modify requirements for Cockpit Shell Layout, Centralized Settings Management, Modular Extensible Dashboard, and Agent Cockpit to support dynamic Single/Dual Agent mode switching and live SSE chat stream consumption.

## Impact

- **Backend Code**: Adds `src/backend/app/api/v1/agent.py`, updates `src/backend/app/api/v1/router.py` and `src/backend/app/schemas/agent.py` (or Pydantic models for chat).
- **Frontend Code**: Updates `settingsStore.ts`, `SettingsView.vue`, `CockpitSidebar.vue`, `DashboardView.vue`, `AgentCockpitView.vue`, `chatStore.ts`, and `client.ts`.
- **Dependencies**: Reuses existing `httpx` in Python backend for async SSE upstream communication; zero new external packages required.
