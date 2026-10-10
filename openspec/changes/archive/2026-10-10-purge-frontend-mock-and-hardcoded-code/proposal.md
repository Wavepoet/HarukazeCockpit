# Proposal

## Why

The frontend cockpit currently retains residual Mock mode toggles, in-memory simulators (`terminal-ws.ts`, `modeStore.ts`, `client.ts`), a 300-line static `mockData.ts` fixture catalog, and numerous hardcoded arrays/fallbacks across multiple views. Even though Live mode was made the default, users can still trigger Mock mode via the sidebar quick switch or settings page, causing the system to unexpectedly fallback to synthetic data and loopback emulators. To achieve an authentic, production-grade autonomous operations cockpit, Mock mode and all hardcoded mock arrays must be permanently expunged, leaving a clean, 100% live REST/WebSocket client architecture.

## What Changes

- **BREAKING**: Permanently remove Mock mode concept, toggles, stores, and in-memory mock handlers across the frontend:
  - Remove Mock/Live quick toggle button from `CockpitSidebar.vue` and replace with real gateway health connectivity indicator (`ONLINE :8000` / `OFFLINE`).
  - Remove Mock mode selection card from `SettingsView.vue`.
  - Refactor `modeStore.ts` into a lightweight connection health store or remove `isMockMode` entirely so the app runs exclusively against live services.
  - Delete `mockData.ts` completely; migrate all entity TypeScript interfaces (`DeviceItem`, `SecurityRuleItem`, `WorkflowStep`, `WorkflowRunItem`, `AuditRecordItem`) to `src/frontend/src/types/models.ts`.
  - Strip all `if (this.isMock)` conditionals, artificial latency sleeps, and fake hash fallbacks from `api/client.ts`.
  - Remove in-browser fake echo terminal implementation (`connectMock`, `handleMockInput`, `processMockCommand`) from `terminal-ws.ts`.
- **Eliminate All Hardcoded Mock Data Across Views**:
  - `DashboardView.vue`: Purge `defaultMockThroughputBars`, `defaultMockWidgets`, mock 18ms latency, and mock text; render dynamic values and clean empty states.
  - `AgentMonitorView.vue`: Purge `defaultMockAlerts`, `defaultSteps`, hardcoded hash `sha256:7f8e12a9b391c4d8e0fa`, and mock pending duration `'12m 45s 前'`.
  - `LogsReportsView.vue`: Purge `rawLogs`, `rawReports`, and `rawInspectors` hardcoded arrays; display live audit entries and graceful empty states when reports/inspectors are unpopulated.
  - `AgentPermissionsView.vue`: Remove hardcoded fallback devices (`SW-CORE-01`, `SRV-APP-PROD-01`) in `permissionMatrix`; bind strictly to `deviceStore.devices`.
  - `AgentCockpitView.vue`: Dynamically generate intent tag suggestions from `deviceStore.devices` instead of hardcoded strings; remove static placeholder conditionals.
  - `chatStore.ts`: Purge `getMockMessages()` and mock keyword response handlers; keep conversation store clean and bound to live backend.
  - `ConnectionConfigView.vue`: Remove mock 18ms latency fallback and remove in-memory device creation bypass.
  - `RunsApprovalView.vue`: Dynamically display the active run's trace snapshot hash instead of static string `4f9e12a89c31405e...b391`.
  - `settingsStore.ts`: Clear dummy API key `sk-demo-hzrukaze-ops-2026` to empty string and clear fake MCP servers to empty list by default.

## Capabilities

### New Capabilities
None.

### Modified Capabilities
- `web-cockpit-frontend`: Remove all Mock mode specifications and simulated loopback transport requirements, establishing that the frontend operates exclusively in Live mode against the backend gateway with zero hardcoded mock fallbacks.

## Impact
- **Frontend Codebase**: Complete removal of `mockData.ts` and in-browser mock simulators; creation of `src/frontend/src/types/models.ts`; streamlined API client and views.
- **User Interface**: No mock mode toggle; sidebar displays real gateway health; all views display real backend records or clean empty states.
- **Backend / APIs**: No backend changes required; backend already serves all necessary endpoints.
