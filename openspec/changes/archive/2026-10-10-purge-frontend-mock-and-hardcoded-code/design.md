# Design

## Context

See `proposal.md` - Why. The frontend web cockpit was originally constructed with a dual-mode transport layer that allowed offline UI inspection using `mockData.ts`, in-browser fake echo terminals in `terminal-ws.ts`, and fallback mock arrays in views. Although Live mode is the operational target, the architecture allows accidental or intentional fallback to Mock mode, which violates production data fidelity.

## Goals / Non-Goals

**Goals:**
- Extract all domain entity TypeScript interfaces into `src/frontend/src/types/models.ts` and permanently delete `src/frontend/src/services/mockData.ts`.
- Eliminate all `isMock` branches, sleep delays, and mock catch fallbacks from `src/frontend/src/api/client.ts`.
- Remove in-browser fake echo terminal simulation from `src/frontend/src/api/terminal-ws.ts`.
- Streamline `modeStore.ts` into a connection health tracker (`backendOnline`, `probeBackend`), removing `isMockMode`, `setMockMode`, and session/localStorage mock keys.
- Remove all Mock toggle UI elements in `CockpitSidebar.vue` and `SettingsView.vue`.
- Purge all hardcoded mock arrays and fake data fallbacks in `DashboardView.vue`, `AgentMonitorView.vue`, `LogsReportsView.vue`, `AgentPermissionsView.vue`, `AgentCockpitView.vue`, `ConnectionConfigView.vue`, `RunsApprovalView.vue`, `chatStore.ts`, and `settingsStore.ts`.
- Ensure all views gracefully display authentic empty states when no records exist.

**Non-Goals:**
- Altering FastAPI backend route signatures or SQLAlchemy models.
- Changing CSS design token styling or existing skin themes (`warm` and `notion`).
- Changing backend security rule logic or device adapter behaviors.

## Decisions

### 1. Model Interfaces Separation (`src/frontend/src/types/models.ts`)
- **Choice**: Move `DeviceItem`, `SecurityRuleItem`, `WorkflowStep`, `WorkflowRunItem`, and `AuditRecordItem` into a dedicated `models.ts` file under `types/`.
- **Rationale**: Removes dependency on `services/mockData.ts`, allowing `mockData.ts` to be deleted without leaving type definition gaps.
- **Alternative considered**: Renaming `mockData.ts` to `types.ts`. Rejected to ensure total physical removal of legacy mock files.

### 2. Elimination of Mock Transport & In-Browser Loopback Terminal
- **Choice**: Strip `this.isMock` branches in `ApiClient`. In `TerminalWsClient`, remove `connectMock`, `handleMockInput`, and `processMockCommand`. The terminal directly connects to `/ws/v1/devices/{device_id}/terminal`.
- **Rationale**: Any terminal interaction must go through the backend PTY interceptor for true command defusal and audit logging.
- **Alternative considered**: Keeping an offline sandbox loopback option for developers. Rejected as user explicitly requested complete mock mode eradication.

### 3. Sidebar and System Status
- **Choice**: Replace the interactive mock toggle card in `CockpitSidebar.vue` with an authentic gateway health indicator:
  - When `/api/v1/health` responds: `LIVE 生产网关` (green pulse) `:8000`
  - When disconnected: `网关离线` (red dot) `RETRYING`
- **Rationale**: Provides genuine infrastructure situational awareness instead of a mode switcher.

### 4. Dynamic Asset Binding in Cockpit Views
- **Choice**:
  - In `AgentCockpitView`, dynamically compute `quickTags` from `deviceStore.devices` (e.g. `@${dev.name}`).
  - In `AgentPermissionsView`, bind `permissionMatrix` directly to `deviceStore.devices`.
  - In `RunsApprovalView`, derive rollback anchor hash dynamically from the active run's `snapshot_diff_ref` or `trace_id`.

## Risks / Trade-offs

- **[Risk]** If FastAPI backend is stopped, views will show empty or error states without mock fallback.
  → **Mitigation**: This is the intended production behavior. Clear loading/empty states and retry indicators notify the operator truthfully.
- **[Risk]** Breaking imports across stores and views that referenced `../services/mockData`.
  → **Mitigation**: Update all imports systematically to point to `../types/models`. Verify with `npm run build` / TypeScript type checking.
