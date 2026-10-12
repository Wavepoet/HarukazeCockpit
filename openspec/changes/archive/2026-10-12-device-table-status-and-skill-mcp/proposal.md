# Proposal

## Why

During cockpit operations, operators encountered three usability and state persistence bugs, along with unactivated prototype features:
1. Terminology inconsistency: "已连接设备台账" is confusing and should be renamed to "连接设备表" (Connected Devices Table).
2. Device reachability state loss on refresh: Testing device connectivity currently marks offline devices as offline only in frontend memory; upon browser reload (F5), devices revert to "online" because credential exceptions in `test_connection` crash before persisting `unreachable` status to PostgreSQL, and response schemas are misaligned with frontend expectations.
3. Excessive UI height in Settings: Skills and MCP server lists in `SettingsView.vue` render as large stacked cards that overrun vertical screen space when many items are added.
4. Dormant Skills and MCP features: Skills switches in the frontend are neither persisted in `localStorage` nor forwarded to backend Agent chat endpoints, and the backend Agent prompt ignores enabled skills; MCP endpoints lack inline management and backend awareness.

## What Changes

- **Terminology Alignment**:
  - Rename "已连接设备台账 (Connected Devices)" to "连接设备表 (Connected Devices Table)" in i18n dictionaries and views.
- **Device Connectivity Probe & Persistence**:
  - Encapsulate credential retrieval, adapter instantiation, and network handshake inside comprehensive exception handling in `test_connection`.
  - Reliably commit device status (`online` or `unreachable`) to PostgreSQL regardless of whether connectivity succeeded or failed.
  - Return aligned response schema `{ device_id, status, is_alive, success, latency_ms, message, error }`.
  - Update frontend `deviceStore` to reflect test results immediately in reactive store state.
- **Compact UI Redesign for Skills & MCP**:
  - Redesign Skills Registry into a responsive 2-column compact grid with search filtering, active count badge, and a max-height scroll container (`max-h-80`).
  - Redesign MCP server list with compact items and add an inline modal/form to register and remove MCP servers.
- **Skill & MCP Activation**:
  - Persist `skills` and `mcpServers` in `localStorage` (`hz_skills`, `hz_mcp_servers`).
  - Forward enabled skill IDs in `streamAgentChat` requests from `chatStore`.
  - Dynamically inject active SRE skill specifications and constraints (`bgp-inspection`, `docker-sandbox-exec`, `rollback-synthesis`, `linux-firewall-audit`) into the Agent's system prompt in `api/v1/agent.py`.

## Capabilities

### New Capabilities
<!-- None -->

### Modified Capabilities
- `web-cockpit-frontend`: Rename device table title in i18n, support compact grid layout and search for Skills & MCP in SettingsView, persist Skills and MCP in `localStorage`, and update device store connectivity status upon probe completion.
- `api-and-credential-service`: Robustly catch credential and network failures during device connectivity tests, persist `online` / `unreachable` status to PostgreSQL, align test-connection response payload, and dynamically inject active SRE skills into Agent system prompt.

## Impact

- **Frontend**: `ConnectionConfigView.vue`, `SettingsView.vue`, `src/frontend/src/i18n/index.ts`, `settingsStore.ts`, `chatStore.ts`, `deviceStore.ts`.
- **Backend**: `app/services/device_service.py`, `app/api/v1/agent.py`.
- **Database**: PostgreSQL `device_assets.status` is reliably updated on probe runs.
- **APIs**: `POST /api/v1/devices/{device_id}/test-connection` response schema augmented with `success`, `latency_ms`, and `message`.
