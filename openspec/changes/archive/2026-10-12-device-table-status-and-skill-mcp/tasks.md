# Tasks

## 1. Terminology & i18n

- [x] 1.1 Update `conn.tableTitle` in `src/frontend/src/i18n/index.ts` from "已连接设备台账" to "连接设备表 (Connected Devices)" (and English to "Connected Devices Table") and verify string lookup
- [x] 1.2 Inspect and update any remaining references to "设备台账" in `src/frontend/src/views/ConnectionConfigView.vue`

## 2. Device Connectivity Status Persistence

- [x] 2.1 Refactor `DeviceService.test_connection` in `src/backend/app/services/device_service.py` to wrap credential retrieval, adapter creation, and probe execution in `try...except`, commit `online`/`unreachable` to PostgreSQL, and return unified response schema with `success`, `is_alive`, `latency_ms`, and `message`
- [x] 2.2 Update `testConnection` in `src/frontend/src/stores/deviceStore.ts` to update the local store device's `status` immediately based on probe results
- [x] 2.3 Update `ConnectionConfigView.vue` `testSingleConnection` and `testAllConnections` to handle the aligned probe payload and maintain consistent state across UI components
- [x] 2.4 Verify with backend test that testing an offline or invalid credential device sets DB status to `unreachable` and persists across query refreshes

## 3. Compact UI Layout for Skills and MCP in Settings

- [x] 3.1 Redesign Skills Registry in `src/frontend/src/views/SettingsView.vue` into a responsive 2-column compact grid (`grid grid-cols-1 lg:grid-cols-2 gap-2.5`) with a max-height scroll container (`max-h-80 overflow-y-auto`)
- [x] 3.2 Add search input filter and active count badge ("X / Y 启用") to the Skills Registry toolbar in `src/frontend/src/views/SettingsView.vue`
- [x] 3.3 Redesign MCP Servers section in `src/frontend/src/views/SettingsView.vue` into a compact list/grid (`max-h-60 overflow-y-auto`) and add an inline modal/form to register new MCP server endpoints with name and URL

## 4. Skills & MCP Persistence and Agent Prompt Activation

- [x] 4.1 Implement `localStorage` synchronization for `skills` (`hz_skills`) and `mcpServers` (`hz_mcp_servers`) in `src/frontend/src/stores/settingsStore.ts`
- [x] 4.2 Update `sendMessage` in `src/frontend/src/stores/chatStore.ts` to extract and forward active skill IDs in `streamAgentChat` request payload
- [x] 4.3 Update `src/backend/app/api/v1/agent.py` to inspect `request.skills` and dynamically append active SRE skill guidance (`bgp-inspection`, `docker-sandbox-exec`, `rollback-synthesis`, `linux-firewall-audit`) to the Agent's system prompt

## 5. Build and End-to-End Verification

- [x] 5.1 Run frontend build `npm run build` in `src/frontend` to verify TypeScript types, template syntax, and build outputs
- [x] 5.2 Run backend tests and verify probe persistence and skill prompt formatting end-to-end
