# Design

## Context

See `proposal.md` for background and motivation. The system manages device assets in PostgreSQL (`device_assets`), stores credentials in OpenBao KV-v2 (`secret/devices/...`), and interacts with devices via `Gateway` adapters (SSH/AsyncSSH/Netmiko). The frontend is a Vue 3 / Vite single page application with Pinia stores (`deviceStore`, `settingsStore`, `chatStore`).

## Goals / Non-Goals

**Goals:**
- Provide zero-desynchronization status persistence: when `POST /api/v1/devices/{id}/test-connection` runs, whether the device is reachable, password-wrong, unreachable, or missing in Vault, the status (`online` or `unreachable`) is committed to PostgreSQL and returned cleanly to the frontend.
- Standardize terminology in the frontend: rename "已连接设备台账" to "连接设备表 (Connected Devices Table)".
- Prevent UI vertical bloat: redesign Skills Registry and MCP sections into responsive 2-column compact cards with search filtering and vertical scroll bounds (`max-h-80` and `max-h-60`).
- True activation of Skills & MCP: persist selections in `localStorage`, send active skills to `/api/v1/agent/chat`, and dynamically inject concrete SRE instructions into the Agent's system prompt.

**Non-Goals:**
- Heavy DB schema migrations for user settings (using browser `localStorage` for client-side settings).
- Implementing a full standalone MCP JSON-RPC protocol worker process (focusing on client endpoint registry and prompt context injection).

## Decisions

### Decision 1: Comprehensive Exception Guard & Transaction Commit in `test_connection`
- **Approach**: In `DeviceService.test_connection`, enclose both `vault_client.read_credentials` and `adapter.check_alive()` in a comprehensive `try...except Exception` block.
- **Rationale**: If a credential path does not exist in OpenBao or network times out, it should be treated as a failed probe rather than an unhandled 503 Server Error. The resulting status (`online` if alive, `unreachable` otherwise) must always be committed to PostgreSQL via `await session.commit()`.
- **Alternatives Considered**: Raising HTTP 500/503 on Vault errors. Discarded because an unmanaged or misconfigured credential renders the device effectively offline/unreachable from the cockpit's perspective; throwing 503 caused frontend catch blocks to set offline in memory while leaving DB as online.

### Decision 2: Aligned Response Schema for Probe Endpoint
- **Approach**: Return `{ device_id, status, is_alive, success, latency_ms, message, error }`.
- **Rationale**: Provides backward compatibility for components expecting `is_alive` while matching frontend `client.ts` expecting `success`, `latency_ms`, and `message`.

### Decision 3: Compact Responsive Grid & Search Filtering in SettingsView
- **Approach**:
  - Replace full-width stacked list (`space-y-3`) with a 2-column responsive grid (`grid grid-cols-1 lg:grid-cols-2 gap-2.5`) wrapped in a container bounded by `max-h-80 overflow-y-auto`.
  - Add search input by name/id and display active count badges (`3 / 4 启用`).
  - Add inline modal/form to register new MCP endpoints with name, endpoint URL, and protocol.
- **Rationale**: Keeps the Settings page readable and compact even when operators install 20+ specialized skills or multiple MCP servers.

### Decision 4: Client Persistence and Dynamic System Prompt Synthesis for Skills
- **Approach**:
  - In `settingsStore.ts`, watch and synchronize `skills` and `mcpServers` with `localStorage` keys `hz_skills` and `hz_mcp_servers`.
  - In `chatStore.ts`, forward `skills: settingsStore.skills.filter(s => s.enabled).map(s => s.id)`.
  - In `api/v1/agent.py`, maintain a dictionary of skill prompts (`SKILL_DEFINITIONS`) and conditionally append `[已激活专业运维技能包 (Active Skills)]` to the Agent's system prompt.
- **Rationale**: Operators immediately observe tangible behavioral differences in Agent reasoning (e.g. mandatory Saga rollback recipes when `rollback-synthesis` is enabled, or strict BGP peer validation when `bgp-inspection` is enabled).

## Risks / Trade-offs

- **[Risk] Missing Vault secret marked as unreachable** → If Vault is temporarily unsealed or secret is misconfigured, device is marked `unreachable` instead of raising 503.
  - *Mitigation*: The response message explicitly details the root cause (e.g. `Secret not found at path: secret/devices/...`), enabling the operator to recognize and remediate the missing credentials.
- **[Risk] LocalStorage lost on different browser profiles** → Skills and MCP configurations are stored per-browser rather than in backend database.
  - *Mitigation*: Acceptable for client-side cockpit preferences, avoiding unnecessary DB tables while providing seamless persistence for the operator's browser session.
