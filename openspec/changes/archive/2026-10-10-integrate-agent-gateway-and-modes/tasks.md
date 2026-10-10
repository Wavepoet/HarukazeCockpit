# Tasks

## 1. Backend FastAPI Agent Gateway & LLM Stream Controller

- [x] 1.1 Create `src/backend/app/schemas/agent.py` defining `AgentChatRequest`, `LLMConfig`, and response event models.
- [x] 1.2 Implement `src/backend/app/api/v1/agent.py` with streaming endpoint `POST /api/v1/agent/chat` supporting single/dual mode prompt assembly, active `DeviceAsset` injection, async upstream LLM stream via `httpx.AsyncClient`, and inline `RuleEngine` command pre-flight evaluation.
- [x] 1.3 Register `agent.router` in `src/backend/app/api/v1/router.py` under prefix `/agent` and verify endpoint availability via FastAPI docs and route tables.
- [x] 1.4 Add unit and integration tests in `tests/test_agent_api.py` covering single agent chat, dual agent chat, upstream error handling, and high-risk command gate interception.

## 2. Frontend Mode State & Settings UI Decoupling

- [x] 2.1 Update `src/frontend/src/stores/settingsStore.ts` to add reactive `agentMode` state (`"single" | "dual"`, default `"single"`) with `localStorage` persistence.
- [x] 2.2 Update `src/frontend/src/views/SettingsView.vue` to add an Agent Architecture Mode selection card allowing explicit toggle between Single Agent (全栈运维) and Dual Agent (网络/主机协同).
- [x] 2.3 Refactor `src/frontend/src/components/layout/CockpitSidebar.vue` to dynamically bind the agent status badge to `settingsStore.agentMode` (`ONLINE 单核全栈` / `ONLINE 双核协同`).
- [x] 2.4 Refactor `src/frontend/src/views/DashboardView.vue` to render dynamic agent telemetry (1/1 unified agent vs 2/2 dual agents) based on `settingsStore.agentMode`.

## 3. Frontend SRE Cockpit & Real Streaming Chat Integration

- [x] 3.1 Update `src/frontend/src/views/AgentCockpitView.vue` to replace the hardcoded "双 Agent" title with the neutral "AI 运维交互座舱就绪", adapting quick intent chips and agent bubble roles dynamically to `agentMode`.
- [x] 3.2 Refactor `src/frontend/src/stores/chatStore.ts` to replace `api.dryRun([text])` with real streaming SSE consumption from `POST /api/v1/agent/chat`, rendering incremental tokens and handling gate morphing cards.
- [x] 3.3 Add API client method in `src/frontend/src/api/client.ts` for agent stream invocation with abort controller support.

## 4. End-to-End Build & Validation

- [x] 4.1 Run `npm run build` in `src/frontend` and verify TypeScript compilation and Vite packaging succeed with 0 errors.
- [x] 4.2 Run `uv run pytest tests/` in `src/backend` and verify all tests pass (including new agent API tests).
- [x] 4.3 Validate change specification integrity via `openspec validate integrate-agent-gateway-and-modes`.
