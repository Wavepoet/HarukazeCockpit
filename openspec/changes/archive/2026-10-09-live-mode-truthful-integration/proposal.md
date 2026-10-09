# Proposal: Live Mode Truthful Integration

## Why

When operators toggle from Mock mode to Live mode in the Cockpit settings, the user interface continues to display simulated mock data because:
1. Mode transitions do not trigger reactive store rehydration or data invalidation across Pinia stores.
2. The frontend API client (`client.ts`) silently falls back to hardcoded mock arrays (`MOCK_WORKFLOWS`, `MOCK_AUDIT_LOGS`) whenever backend endpoints return empty collections.
3. Views such as Connection Configuration, Dashboard, and Logs & Reports contain hardcoded static datasets or simulate operations with client-side timers instead of invoking live FastAPI endpoints (`/devices/{id}/test-connection`, `/audit-logs`).
4. The database currently lacks active demonstration records for workflow runs and command audit logs, causing live queries to return empty sets.

This change eliminates silent mock fallbacks, establishes automatic store rehydration upon mode transitions, wires operational views to live backend endpoints, and seeds active PostgreSQL records for out-of-the-box live visibility.

## What Changes

- **Global Mode Transition Reactivity**: Enhance `modeStore` to dispatch reactive store rehydration (`refreshAllStores`) upon switching between Mock and Live modes, clearing stale in-memory mock datasets and pulling fresh live data.
- **Zero Silent Mock Fallback**: Remove all fallback logic in `src/frontend/src/api/client.ts` that substitutes `MOCK_WORKFLOWS`, `MOCK_AUDIT_LOGS`, or `MOCK_DEVICES` when live endpoints return empty collections. Render genuine empty states when tables contain no records.
- **Live Endpoint Integration in Views**:
  - `ConnectionConfigView`: Fetch devices on mount, wire connection probes to `POST /api/v1/devices/{id}/test-connection`, and create devices via `POST /api/v1/devices`.
  - `AgentMonitorView`: Bind pipeline runs and human approval queues strictly to `GET /api/v1/runs` and `POST /api/v1/approvals/{id}/decision`.
  - `LogsReportsView`: Fetch real audit records from `GET /api/v1/audit-logs` and render live commands, judgment actions (`BLOCK`/`ALLOW`), and timestamps.
  - `DashboardView`: Dynamically bind device counts and security block totals to live stores instead of hardcoded numbers.
  - `WebPtyTerminalView`: Reconnect terminals on mode transition and default to verified database device IDs.
- **Active Seed Data**: Provide a seed script and database initialization entries for live demonstration: an active approval ticket (`AWAITING_APPROVAL`) on `demo-cisco-core-01` and genuine security audit logs (`BLOCK` and `ALLOW` records).

## Capabilities

### New Capabilities
*(None)*

### Modified Capabilities
- `web-cockpit-frontend`: Modify `Dual-Mode Transport Engine (Live and Mock)`, `Device Connection Configuration and Health Probing`, and `Logs and Reports Repository with Tag Search` requirements to mandate reactive store rehydration without mock fallbacks and direct view-to-API integration in Live mode.

## Impact

- **Frontend**: `src/frontend/src/stores/modeStore.ts`, `src/frontend/src/api/client.ts`, `ConnectionConfigView.vue`, `AgentMonitorView.vue`, `LogsReportsView.vue`, `DashboardView.vue`, `WebPtyTerminalView.vue`.
- **Backend / Database**: SQL seed migration or init script to populate initial active demo records in `runs` and `command_audit_logs`.
- **Breaking Changes**: None. Mock mode remains completely operational for offline sandboxing.
