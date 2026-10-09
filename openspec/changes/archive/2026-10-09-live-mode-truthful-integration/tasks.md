# Tasks

## 1. PostgreSQL Demonstration Data Seeding

- [x] 1.1 Implement and execute a demonstration seed script (`src/backend/scripts/seed_demo_data.py`) to inject an active pending approval workflow (`AWAITING_APPROVAL`) on `demo-cisco-core-01` and genuine command audit logs (`BLOCK` and `ALLOW` records) into PostgreSQL, verifying responses via `curl -s http://127.0.0.1:8000/api/v1/runs` and `curl -s http://127.0.0.1:8000/api/v1/audit-logs`

## 2. Global Mode Rehydration & Truthful API Client

- [x] 2.1 Implement `refreshAllStores()` in `src/frontend/src/stores/modeStore.ts` that clears in-memory state and rehydrates `deviceStore`, `workflowStore`, `ruleStore`, and `auditStore` upon mode toggle, verifying state changes in Settings
- [x] 2.2 Refactor `src/frontend/src/api/client.ts` to strictly eliminate all silent mock fallback substitution (`MOCK_WORKFLOWS`, `MOCK_AUDIT_LOGS`, `MOCK_DEVICES`) in Live mode, returning authentic backend payloads and empty states

## 3. View-Level Live Endpoint Integration

- [x] 3.1 Update `ConnectionConfigView.vue` to fetch devices on `onMounted`, replace timer alerts with real `api.testConnection(dev.id)` calls, and persist new devices via `POST /api/v1/devices`
- [x] 3.2 Update `LogsReportsView.vue` to replace hardcoded `rawLogs` with real audit entries from `auditStore` (command, operator, ALLOW/BLOCK verdict, execution latency)
- [x] 3.3 Update `DashboardView.vue` to dynamically calculate device counts and blocked command metrics from reactive stores instead of static HTML text
- [x] 3.4 Update `WebPtyTerminalView.vue` to watch `modeStore.isMockMode` for dynamic reconnection and default terminal selection to active database device IDs

## 4. Verification and Build Validation

- [x] 4.1 Execute `npm run build` in `src/frontend` to verify 0 TypeScript/Vite compilation errors
- [x] 4.2 Validate full live mode integration by toggling mode in Settings, verifying live API queries through port 5173 reverse proxy, and confirming active records display without mock artifacts
