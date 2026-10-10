# Spec Delta

## MODIFIED Requirements

### Requirement: Dual-Mode Transport Engine (Live and Mock)
The system SHALL provide a pure Live transport layer connecting directly to FastAPI REST endpoints, SSE streams, and WebSocket gateways, with zero synthetic mock modes, zero in-memory fallback simulators, and zero artificial delays. The API client SHALL strictly dispatch real network requests and return genuine backend responses without substituting mock fixtures, displaying clear empty states when collections are empty. The application SHALL NOT offer any user-facing Mock mode toggles or in-browser simulated terminal loops.

#### Scenario: Operating in offline Mock mode
- **WHEN** user accesses the application
- **THEN** the system operates exclusively via live backend connections and does not activate mock mode simulators, mock timers, or loopback echoes

#### Scenario: Operating in Live mode with real backend services
- **WHEN** user connects to backend services and health check succeeds at `/api/v1/health`
- **THEN** device and rule stores fetch paginated payloads from `/api/v1/devices` and `/api/v1/rules`, extracting `items` into reactive collections without type errors

#### Scenario: Submitting approval decisions in Live mode
- **WHEN** user approves or rejects an approval ticket in Live mode
- **THEN** the client sends a `POST` request to `/api/v1/approvals/{trace_id}/decision` containing the corresponding decision verdict (`APPROVED` or `REJECTED`) and updates workflow status accordingly

#### Scenario: Reactive store rehydration on mode toggle
- **WHEN** user triggers a store refresh or reconnection probe
- **THEN** the application invalidates existing in-memory data, triggers parallel `fetch` operations on `deviceStore`, `workflowStore`, `ruleStore`, and `auditStore`, and queries live backend endpoints

#### Scenario: Truthful representation of empty collections in Live mode
- **WHEN** backend endpoints return an empty collection (`items: []`) in Live mode
- **THEN** the API client resolves the empty array directly and the views render a truthful empty state without falling back to mock fixtures

### Requirement: Device Connection Configuration and Health Probing
The system SHALL provide a Connection Configuration workspace (`ConnectionConfigView`) allowing operators to register new device connection profiles (SSH/NETCONF credentials, port, platform type), view connected devices fetched reactively on component mount, and execute instant connection probes directly against backend endpoints.

#### Scenario: Testing device connectivity
- **WHEN** user clicks "Test Connection" on any registered device card or table row
- **THEN** the system issues a `POST` request to `/api/v1/devices/{id}/test-connection` and displays actual latency, handshake verification status, and authentication verdict

#### Scenario: Creating device asset in Live mode
- **WHEN** user submits a new device form in Live mode
- **THEN** the system dispatches a `POST` request to `/api/v1/devices`, persists the asset in PostgreSQL, and reloads the device table

### Requirement: Centralized Settings Management
The system SHALL provide a comprehensive Settings workspace (`SettingsView`) structured into System Settings (skin selection, language preference), AI Settings (LLM API endpoint, API key, model selection, skill switches, MCP servers), Agent Strategy Settings (collaboration mode, reflection depth, risk approval thresholds), and Other Settings (monitoring probe interval, log retention), without any mock runtime toggles.

#### Scenario: Configuring LLM API and skills in Settings
- **WHEN** user updates the LLM API endpoint, model name, and toggles custom skills in the AI Settings tab
- **THEN** the settings store persists the configuration and updates agent invocation payloads without requiring page reload
