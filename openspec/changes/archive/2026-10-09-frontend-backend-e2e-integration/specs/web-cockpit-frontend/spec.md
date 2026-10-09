# Spec Delta: web-cockpit-frontend

## MODIFIED Requirements

### Requirement: Dual-Mode Transport Engine (Live and Mock)
The system SHALL provide a global transport layer supporting both Live mode (connected to FastAPI REST endpoints, SSE streams, and WebSocket gateways) and Mock mode (in-memory mock generator with simulated delays, typing wave streams, and local echo terminal). When in Live mode, the frontend API client SHALL seamlessly unwrap paginated responses (`items`), query the canonical `/api/v1/audit-logs` endpoint, dispatch structured approval decisions (`decision: "APPROVED" | "REJECTED"`), and pass numeric device IDs to `/ws/v1/devices/{device_id}/terminal`. Operators SHALL toggle modes exclusively within the Settings workspace under System Settings or have Mock mode automatically activate when backend health probes fail.

#### Scenario: Operating in offline Mock mode
- **WHEN** the application runs with Mock mode enabled via the Settings workspace
- **THEN** all 7 workspaces operate with realistic mock data, chat replies simulate streaming delays, PTY terminal echoes mock device shells with live defusal on high-risk commands, and approval flows update mock state without requiring backend network services

#### Scenario: Operating in Live mode with real backend services
- **WHEN** user enables Live mode and backend health check succeeds at `/api/v1/health`
- **THEN** device and rule stores fetch paginated payloads from `/api/v1/devices` and `/api/v1/rules`, extracting `items` into reactive collections without type errors

#### Scenario: Submitting approval decisions in Live mode
- **WHEN** user approves or rejects an approval ticket in Live mode
- **THEN** the client sends a `POST` request to `/api/v1/approvals/{trace_id}/decision` containing the corresponding decision verdict (`APPROVED` or `REJECTED`) and updates workflow status accordingly
