# Spec Delta: api-and-credential-service

## Purpose

Defines the business services, RESTful API controllers, zero-trust OpenBao credential integration, automated redaction, and real-time Server-Sent Events (SSE) audit log streaming for hzrukazeCockpit.

## ADDED Requirements

### Requirement: Device Asset Management and Zero-Knowledge Credential Registration
The system SHALL provide REST endpoints for registering, listing, viewing, and deleting device assets. When device registration includes authentication credentials (such as password, SSH private key, or enable password), the system SHALL store these credentials exclusively in OpenBao KV-v2 vault storage under a dedicated path, storing only the opaque vault path reference `credential_ref` in PostgreSQL. All API responses returning device information SHALL strictly omit credential secrets.

#### Scenario: Registering device asset with inline credentials
- **WHEN** an operator submits `POST /api/v1/devices` with device details and inline credentials (username and password or private_key)
- **THEN** the system stores the credentials in OpenBao, persists the asset record in PostgreSQL referencing the OpenBao path, and returns a 201 response containing device details without any password or private key fields

#### Scenario: Listing and retrieving device assets
- **WHEN** an operator requests `GET /api/v1/devices` or `GET /api/v1/devices/{device_id}`
- **THEN** the system returns device metadata including name, IP address, port, platform, category, status, and credential_ref, strictly omitting any plaintext secrets or private keys

### Requirement: Command Execution Proxy and Just-In-Time Credential Retrieval
The system SHALL provide a command execution proxy endpoint at `POST /api/v1/devices/{device_id}/execute`. The system SHALL verify device existence, retrieve credentials just-in-time from OpenBao into transient memory only for the duration of the SSH connection and command execution, enforce pre-execution security rule evaluation, record a structured audit log, and return the execution result without exposing credentials.

#### Scenario: Executing an allowed command on target device
- **WHEN** a client submits `POST /api/v1/devices/{device_id}/execute` with command `"uname -a"`
- **THEN** the system fetches credentials from OpenBao in memory, verifies the command passes security rule checks, executes the command via the appropriate device adapter, records an audit log entry, and returns the execution result with stdout and exit code 0

#### Scenario: Intercepting a high-risk prohibited command
- **WHEN** a client submits `POST /api/v1/devices/{device_id}/execute` with command `"rm -rf /"`
- **THEN** the system blocks execution prior to SSH dispatch, records a blocked audit log entry, and returns a 403 Forbidden response with details of the violated security rule

### Requirement: Real-Time Audit Streaming via Server-Sent Events
The system SHALL expose a real-time event streaming endpoint at `GET /api/v1/audit-logs/stream` adhering to the `text/event-stream` (Server-Sent Events) protocol. Every command execution, rule interception, and approval event SHALL be broadcast to all connected SSE clients in real time.

#### Scenario: Client connects to live audit stream
- **WHEN** a client initiates an HTTP GET request to `/api/v1/audit-logs/stream`
- **THEN** the system establishes a persistent SSE connection with headers `Content-Type: text/event-stream` and `Cache-Control: no-cache` and begins streaming live audit log events as they occur

#### Scenario: Event broadcast on command execution
- **WHEN** a command is executed or blocked through the execution proxy
- **THEN** an audit event containing execution metadata, matched rule ID, verdict, and timestamp is pushed to all active SSE subscriber queues

### Requirement: Automated Sensitive Data Redaction
The system SHALL sanitize commands, output snippets, audit logs, and SSE events against known sensitive information patterns (including private keys, password flags, and authorization tokens) to prevent credential leakage to AI agents, log files, or Web clients.

#### Scenario: Redacting private key blocks in command output
- **WHEN** a command output contains an RSA or OpenSSH private key block starting with `-----BEGIN ... PRIVATE KEY-----`
- **THEN** the system replaces the entire private key block with `[REDACTED_PRIVATE_KEY]` prior to storing in audit logs or broadcasting over SSE

#### Scenario: Masking password arguments in command strings
- **WHEN** a command line contains cleartext password parameters such as `-p <secret>` or `--password=<secret>`
- **THEN** the system sanitizes the password value to `[REDACTED_PASSWORD]` in the persisted audit log and event stream
