# Spec Delta: web-cockpit-frontend

## MODIFIED Requirements

### Requirement: Dual-Mode Transport Engine (Live and Mock)
The system SHALL provide a global transport layer supporting both Live mode (connected to FastAPI REST endpoints, SSE streams, and WebSocket gateways) and Mock mode (in-memory mock generator with simulated delays, typing wave streams, and local echo terminal). When toggling from Mock to Live mode, the system SHALL automatically trigger reactive store rehydration across all active Pinia stores (`deviceStore`, `workflowStore`, `ruleStore`, `auditStore`), purge stale mock collections from memory, and query live backend endpoints. In Live mode, the frontend API client SHALL strictly return genuine backend responses without silently substituting mock data fixtures (`MOCK_WORKFLOWS`, `MOCK_AUDIT_LOGS`, `MOCK_DEVICES`) when collections are empty, displaying clear empty states instead. Operators SHALL toggle modes exclusively within the Settings workspace under System Settings or have Mock mode automatically activate when backend health probes fail.

#### Scenario: Operating in offline Mock mode
- **WHEN** the application runs with Mock mode enabled via the Settings workspace
- **THEN** all 7 workspaces operate with realistic mock data, chat replies simulate streaming delays, PTY terminal echoes mock device shells with live defusal on high-risk commands, and approval flows update mock state without requiring backend network services

#### Scenario: Operating in Live mode with real backend services
- **WHEN** user enables Live mode and backend health check succeeds at `/api/v1/health`
- **THEN** device and rule stores fetch paginated payloads from `/api/v1/devices` and `/api/v1/rules`, extracting `items` into reactive collections without type errors

#### Scenario: Submitting approval decisions in Live mode
- **WHEN** user approves or rejects an approval ticket in Live mode
- **THEN** the client sends a `POST` request to `/api/v1/approvals/{trace_id}/decision` containing the corresponding decision verdict (`APPROVED` or `REJECTED`) and updates workflow status accordingly

#### Scenario: Reactive store rehydration on mode toggle
- **WHEN** operator toggles the runtime engine mode in Settings from Mock to Live
- **THEN** `modeStore` invalidates existing in-memory data, triggers parallel `fetch` operations on `deviceStore`, `workflowStore`, `ruleStore`, and `auditStore`, and notifies operator via toast notification

#### Scenario: Truthful representation of empty collections in Live mode
- **WHEN** backend endpoints return an empty collection (`items: []`) in Live mode
- **THEN** the API client resolves the empty array directly and the views render a truthful empty state without falling back to mock fixtures

### Requirement: Device Connection Configuration and Health Probing
The system SHALL provide a Connection Configuration workspace (`ConnectionConfigView`) allowing operators to register new device connection profiles (SSH/NETCONF credentials, port, platform type), view connected devices fetched reactively on component mount, and execute instant connection probes against backend endpoints in Live mode or local simulators in Mock mode.

#### Scenario: Testing device connectivity
- **WHEN** user clicks "Test Connection" on any registered device card or table row
- **THEN** the system issues a `POST` request to `/api/v1/devices/{id}/test-connection` in Live mode (or simulates network probe in Mock mode) and displays actual latency, handshake verification status, and authentication verdict

#### Scenario: Creating device asset in Live mode
- **WHEN** user submits a new device form in Live mode
- **THEN** the system dispatches a `POST` request to `/api/v1/devices`, persists the asset in PostgreSQL, and reloads the device table

### Requirement: Logs and Reports Repository with Tag Search
The system SHALL provide a unified Logs and Reports Repository workspace (`LogsReportsView`) containing Log Repository (device-specific CLI interaction logs sourced from `/api/v1/audit-logs` in Live mode), Report Repository (inspection and change completion reports), and Inspector Check Logs (compliance rule audit logs), all searchable by arbitrary metadata tags.

#### Scenario: Searching records by tag
- **WHEN** user enters a tag such as `#bgp-change` or `#device-sw-core-01` into the search bar
- **THEN** the view instantly filters across logs, generated reports, and inspector records matching the selected tag

#### Scenario: Live mode audit log synchronization in repository view
- **WHEN** user opens the Logs and Reports Repository in Live mode
- **THEN** the Log Repository section populates with real audit log records fetched from `auditStore` displaying actual executed commands, operators, and defense judgment actions (`ALLOW` or `BLOCK`)
