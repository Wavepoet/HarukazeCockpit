# Tasks

## 1. Types Extraction & Legacy Mock File Removal

- [x] 1.1 Create `src/frontend/src/types/models.ts` containing domain entity interfaces (`DeviceItem`, `SecurityRuleItem`, `WorkflowStep`, `WorkflowRunItem`, `AuditRecordItem`, `DryRunCommandResult`, `DryRunResponse`) and verify file existence.
- [x] 1.2 Update all store files and view components to import types from `@/types/models` or relative `../types/models` instead of `../services/mockData`.
- [x] 1.3 Delete `src/frontend/src/services/mockData.ts` and verify with `git grep mockData src/frontend` that zero references remain.

## 2. API Client & Terminal Transport Streamlining

- [x] 2.1 Refactor `src/frontend/src/api/client.ts` to remove `isMock`, artificial sleep delays, and mock signature fallbacks, verifying all methods dispatch pure HTTP requests.
- [x] 2.2 Refactor `src/frontend/src/api/terminal-ws.ts` to remove `connectMock`, `handleMockInput`, and `processMockCommand`, retaining exclusively live WebSocket streaming.

## 3. Mode Store & Navigation Shell Cleanup

- [x] 3.1 Refactor `src/frontend/src/stores/modeStore.ts` to eliminate `isMockMode`, `setMockMode`, and legacy localStorage keys, retaining `backendOnline` health check and store refresh logic.
- [x] 3.2 Update `src/frontend/src/components/layout/CockpitSidebar.vue` to remove the clickable Mock toggle button and replace with a live backend health badge (`LIVE 生产 :8000` / `网关离线`).
- [x] 3.3 Update `src/frontend/src/views/SettingsView.vue` to remove the Mock mode selection card and clean corresponding mode switch methods.

## 4. Purging Hardcoded Mock Arrays & View Polishing

- [x] 4.1 Update `src/frontend/src/views/DashboardView.vue` to remove `defaultMockThroughputBars`, `defaultMockWidgets`, mock 18ms latency, and mock text, rendering authentic metrics and empty states.
- [x] 4.2 Update `src/frontend/src/views/AgentMonitorView.vue` to remove `defaultMockAlerts`, `defaultSteps`, static sha256 hash, and mock pending times.
- [x] 4.3 Update `src/frontend/src/views/LogsReportsView.vue` to remove `rawLogs`, `rawReports`, and `rawInspectors`, displaying live logs from `auditStore` and clean empty states for unpopulated reports/inspectors.
- [x] 4.4 Update `src/frontend/src/views/AgentPermissionsView.vue` to remove fallback mock devices and bind `permissionMatrix` dynamically to `deviceStore.devices`.
- [x] 4.5 Update `src/frontend/src/views/AgentCockpitView.vue` and `src/frontend/src/stores/chatStore.ts` to purge `getMockMessages()`, fake keyword response timers, and compute `@device` quick tags dynamically from `deviceStore.devices`.
- [x] 4.6 Update `src/frontend/src/views/ConnectionConfigView.vue`, `src/frontend/src/views/RunsApprovalView.vue`, and `src/frontend/src/stores/settingsStore.ts` to remove mock latency checks, static hash anchors, and fake default API keys/MCP servers.

## 5. Build Verification & Integrity Check

- [x] 5.1 Run `npm run build` in `src/frontend` and verify complete TypeScript compilation and Vite build with 0 errors.
- [x] 5.2 Run `openspec validate --change purge-frontend-mock-and-hardcoded-code` to confirm OpenSpec change specification integrity.
