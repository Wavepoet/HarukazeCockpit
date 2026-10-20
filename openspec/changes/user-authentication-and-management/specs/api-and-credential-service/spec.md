# Spec Delta

## ADDED Requirements

### Requirement: Mandatory API and WebSocket Authentication Guard
The system SHALL require all inbound external REST API endpoints and interactive WebSocket endpoints to authenticate the caller via a valid Bearer JWT, with explicit exceptions for public whitelist routes.
1. The whitelist routes that SHALL NOT require authentication comprise `POST /api/v1/auth/login`, `GET /api/v1/health`, and documentation endpoints (`/openapi.json`, `/docs`, `/redoc`).
2. Requests to any other REST endpoint without a valid Bearer Token SHALL be immediately rejected with HTTP 401 Unauthorized.
3. The WebPTY WebSocket endpoint at `/api/v1/pty/ws` SHALL require a valid JWT passed in the connection query parameters or WebSocket subprotocol; connections presenting missing, expired, or invalid tokens SHALL be closed with WebSocket status code 4001.

#### Scenario: Unauthenticated request rejected
- **WHEN** client sends `GET /api/v1/devices` without an `Authorization: Bearer <token>` header
- **THEN** system responds with HTTP 401 Unauthorized

#### Scenario: WebPTY connection rejected without token
- **WHEN** client attempts WebSocket connection to `/api/v1/pty/ws?device_id=123` without auth token
- **THEN** backend terminates connection with WebSocket close code 4001 Unauthorized

#### Scenario: Authenticated request succeeds
- **WHEN** client sends `GET /api/v1/devices` with valid operator or admin Bearer token
- **THEN** request is processed and device inventory is returned
