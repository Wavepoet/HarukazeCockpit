# Technical Design: Live Mode Truthful Integration

## Context

The HarukazeCockpit architecture features a dual-mode transport layer: Mock mode provides a self-contained offline simulator for UI evaluation, while Live mode connects through Vite's reverse proxy to a FastAPI backend on port 8000 backed by PostgreSQL 16.

Previously, toggling between modes only altered local storage flags while Pinia stores remained pinned to their initial in-memory state. Furthermore, `ApiClient` contained fallback logic that substituted mock fixtures whenever backend endpoints returned empty collections, masking live database states and leading operators to conclude the system was still simulated.

## Goals / Non-Goals

**Goals:**
- Provide instantaneous, global reactive rehydration across all Pinia stores upon mode transitions.
- Enforce strict truthfulness in `ApiClient`: in Live mode, empty collections from the database must resolve as empty arrays and render informative empty states.
- Connect operational actions in views (`ConnectionConfigView`, `LogsReportsView`, `DashboardView`, `AgentMonitorView`) to real FastAPI endpoints.
- Provide active seed data in PostgreSQL (a pending approval workflow and security audit logs) so operators immediately observe active data flow in Live mode.

**Non-Goals:**
- Removing Mock mode: Mock mode must remain completely intact for offline development.
- Rebuilding the Temporal cluster or altering production container topologies.

## Decisions

### 1. Centralized Rehydration Pipeline in `modeStore`
- **Choice**: Extend `modeStore` with an exported `refreshAllStores()` method invoked whenever `setMockMode` changes. This method clears store caches, checks `/api/v1/health`, and concurrently triggers `fetchDevices()`, `fetchRuns()`, `fetchRules()`, and `fetchLogs()`.
- **Alternatives Considered**:
  - *Per-component polling*: Rejected due to high network overhead and inconsistent state across tabs.
  - *Manual page reload (`window.location.reload()`)*: Rejected because hard reloads disrupt single-page application state and cause visual flickering.

### 2. Elimination of Silent Mock Fallbacks in `ApiClient`
- **Choice**: In `src/frontend/src/api/client.ts`, when `!this.isMock`, endpoints must strictly return parsed server items (e.g. `rawItems.map(...)`) without checking `if (rawItems.length === 0) return [...MOCK_ITEMS]`.
- **Alternatives Considered**:
  - *Auto-seed backend on empty GET*: Rejected as GET endpoints should remain idempotent and read-only.

### 3. Direct View Integration
- **ConnectionConfigView**: Call `deviceStore.fetchDevices()` on `onMounted`. Replace simulated `alert()` with `api.testConnection(dev.id)` and `api.testAllConnections()`. Bind asset creation to `POST /api/v1/devices`.
- **LogsReportsView**: Replace static `rawLogs` with `auditStore.logs` populated from `GET /api/v1/audit-logs`.
- **DashboardView**: Dynamically calculate device count from `deviceStore.devices.length` and security blocks from `auditStore.logs`.
- **WebPtyTerminalView**: Add `watch(() => modeStore.isMockMode)` to re-establish Web-PTY WebSocket or mock buffer when mode toggles.

### 4. Idempotent PostgreSQL Demonstration Seeding
- **Choice**: Create an idempotent SQL seed migration or Python script populating `command_audit_logs` (sample `BLOCK` and `ALLOW` records) and pending approval saga workflows, ensuring a lively out-of-the-box Live dashboard experience.

## Risks / Trade-offs

- **[Risk] Unreachable device IPs in live connection probe**: In dev environments, `demo-linux-edge-01` (192.168.10.15) may be unreachable over physical network.  
  *Mitigation*: FastAPI's `test_device_connection` returns `{ success: false, message: "Connection refused / timeout" }`. The UI gracefully displays connection failure badge and latency without crashing.
- **[Risk] Store circular dependency**: `modeStore` triggering other stores might create circular import issues.  
  *Mitigation*: Lazily resolve stores inside `refreshAllStores()` or export a registration hook.
