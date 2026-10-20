# api-and-credential-service Specification

## Purpose
Defines the business services, RESTful API controllers, zero-trust OpenBao credential integration, automated redaction, and real-time Server-Sent Events (SSE) audit log streaming for HarukazeCockpit.

## Requirements

### Requirement: Device Asset Management and Zero-Knowledge Credential Registration
The system SHALL provide REST endpoints for registering, listing, viewing, updating, and deleting device assets across multiple connection protocols (`ssh`, `netconf`, `restconf`, `vendor_api`, `telnet`, `snmp`). When device registration or update includes authentication credentials (such as password, SSH private key, enable password, bearer token, API key, or SNMP community string), the system SHALL store these credentials in OpenBao KV-v2 vault storage under a dedicated path, storing the opaque vault path reference `credential_ref` in PostgreSQL. To guarantee durability against container resets, the system SHALL ensure OpenBao utilizes persistent disk storage and SHALL maintain an AES-256-GCM encrypted local fallback in PostgreSQL, automatically rehydrating OpenBao credentials if the Vault secret is missing or lost. All API responses returning device information SHALL strictly omit credential secrets while safely including non-secret identity fields (such as `username`). The system SHALL provide a `PATCH /api/v1/devices/{device_id}` endpoint to update device fields (including `protocol`, `port`, collection templates, tags, and `protocol_options`), and optionally update credentials. When updating credentials, the system SHALL perform an incremental merge with existing secrets, preserving any previously set password or private key if not explicitly overwritten by the update payload. The system SHALL provide a `POST /api/v1/devices/{device_id}/test-connection` endpoint to test reachability and authentication against managed devices using their designated connection protocol; the probe routine SHALL encapsulate all credential retrieval and protocol handshake exceptions, reliably commit the resulting device status (`online` or `unreachable`) to PostgreSQL, and return a unified response containing `device_id`, `status`, `is_alive`, `success`, `latency_ms`, and `message`.

#### Scenario: Registering device asset with inline credentials
- **WHEN** an operator submits `POST /api/v1/devices` with device details and inline credentials (username and password or private_key)
- **THEN** the system stores the credentials in OpenBao, persists the asset record in PostgreSQL referencing the OpenBao path and retaining an encrypted local backup, and returns a 201 response containing device details without any plaintext password or private key fields

#### Scenario: Listing and retrieving device assets
- **WHEN** an operator requests `GET /api/v1/devices` or `GET /api/v1/devices/{device_id}`
- **THEN** the system returns device metadata including name, IP address, port, platform, category, protocol, status, and credential_ref, strictly omitting any plaintext secrets or private keys

#### Scenario: Updating device configuration via PATCH
- **WHEN** an operator submits a `PATCH /api/v1/devices/{device_id}` request with updated fields (such as name, IP, port, protocol, category, collector_template, or tags) and optional partial or empty credentials
- **THEN** the system verifies device existence, updates the metadata in PostgreSQL, and if partial credentials are provided, reads existing secrets from Vault, merges non-empty fields, writes the merged credentials back to Vault without wiping unsupplied passwords, and returns the updated device response with status 200 without exposing credentials

#### Scenario: Updating device without credentials preserves existing vault secrets
- **WHEN** an operator submits a `PATCH /api/v1/devices/{device_id}` request containing only metadata changes and omitting `credentials`
- **THEN** the system updates device metadata without modifying or deleting the existing OpenBao credentials referenced by `credential_ref`

#### Scenario: Testing connection with missing or invalid credentials
- **WHEN** a client calls `POST /api/v1/devices/{device_id}/test-connection` on a device with invalid or missing credentials in OpenBao
- **THEN** the system attempts self-healing from encrypted database backup if available, and if still unreachable, handles the exception gracefully, sets the device status to `unreachable` in PostgreSQL, commits the transaction, and returns HTTP 200 with `success: false`, `is_alive: false`, `status: "unreachable"`, and an informative error message

#### Scenario: Testing connection with reachable device
- **WHEN** a client calls `POST /api/v1/devices/{device_id}/test-connection` on a reachable device with valid credentials
- **THEN** the system verifies the live handshake, updates the device status to `online` in PostgreSQL, commits the transaction, and returns HTTP 200 with `success: true`, `is_alive: true`, `status: "online"`, and measured `latency_ms`

#### Scenario: Registering RESTCONF device with API token in Vault
- **WHEN** an operator registers a device with `protocol: "restconf"`, `port: 443`, and an inline bearer token
- **THEN** the system stores the token in OpenBao under the device secret path, records `protocol: "restconf"` and TLS settings in PostgreSQL, and omits the token from the 201 response.

#### Scenario: Testing connection against RESTCONF device
- **WHEN** an operator calls `POST /api/v1/devices/{device_id}/test-connection` for a RESTCONF asset
- **THEN** the system retrieves the token from OpenBao, executes a lightweight HTTPS probe via `RestconfAdapter.check_alive()`, updates the asset status to `online`, and returns measured latency in milliseconds.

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

### Requirement: Asynchronous Change Run Execution and CQRS Projection
The system SHALL provide `POST /api/v1/runs` to asynchronously initiate change execution on managed target devices via Temporal `DeviceChangeWorkflow`. The system SHALL persist an initial single-row snapshot record in `change_runs` with status `INIT`, progress 0, and return an HTTP `202 Accepted` response containing the unique `trace_id` and a `Location: /api/v1/runs/{trace_id}` header. The system SHALL provide `GET /api/v1/runs` for paginated filtering and `GET /api/v1/runs/{trace_id}` for inspecting run state.

#### Scenario: Submitting a valid asynchronous change run
- **WHEN** an operator posts a change request with `device_id`, list of commands, and `operator` identity to `POST /api/v1/runs`
- **THEN** the system generates a unique `trace_id`, enqueues the `DeviceChangeWorkflow`, inserts a row in `change_runs`, and returns `202 Accepted` with the trace_id and location header

#### Scenario: Querying change runs with status filter
- **WHEN** an operator requests `GET /api/v1/runs?status=AWAITING_APPROVAL&limit=10`
- **THEN** the system queries the `change_runs` table using indexed columns and returns a paginated list of matching run summaries

### Requirement: Real-Time Run Progress Streaming via Server-Sent Events
The system SHALL provide a real-time progress streaming endpoint at `GET /api/v1/runs/{trace_id}/events` adhering to `text/event-stream` (Server-Sent Events). The system SHALL query the in-memory workflow execution status, broadcast state transitions, current steps, and progress percentages (0-100) to connected clients, and emit a terminal event before closing the stream when the run completes, fails, or rolls back.

#### Scenario: Client streams progress of an active change run
- **WHEN** a client connects to `GET /api/v1/runs/{trace_id}/events`
- **THEN** the system establishes a persistent SSE connection and streams progress updates and status changes as delta events until the workflow terminates

#### Scenario: Stream terminates on workflow completion
- **WHEN** the target workflow reaches a terminal status (`COMPLETED`, `FAILED`, `ROLLED_BACK`)
- **THEN** the system emits a final `event: finish` payload containing the final status and gracefully closes the SSE response

### Requirement: Human Operator Approval and Rollback Decision Gate
The system SHALL expose endpoints to list pending approval gates and submit operator decisions. The system SHALL provide `GET /api/v1/approvals/pending` to query runs awaiting approval, `POST /api/v1/approvals/{trace_id}/decision` to signal approval or rejection, and `POST /api/v1/runs/{trace_id}/rollback-confirm` to signal operator confirmation or cancellation of Saga compensation.

#### Scenario: Listing pending approvals
- **WHEN** an operator calls `GET /api/v1/approvals/pending`
- **THEN** the system returns all change runs currently in `AWAITING_APPROVAL` status with device details and commands pending execution

#### Scenario: Approving a pending change run
- **WHEN** an operator submits `POST /api/v1/approvals/{trace_id}/decision` with decision `"APPROVED"` and approver name
- **THEN** the system dispatches the `approval_decision` Signal to the Temporal workflow, updates the `change_runs` record, and returns a 200 OK response

#### Scenario: Confirming a Saga rollback
- **WHEN** an operator submits `POST /api/v1/runs/{trace_id}/rollback-confirm` with confirmed `true`
- **THEN** the system dispatches the `confirm_rollback` Signal to the suspended workflow to initiate reverse compensation

### Requirement: Security Rules Management and Dry-Run Sandbox Evaluation
The system SHALL provide REST endpoints for managing security rules in the database store (`/api/v1/rules`), triggering bi-directional file synchronization (`/api/v1/rules/sync`), and performing zero-side-effect pre-flight rule evaluation (`POST /api/v1/rules/dry-run`).

#### Scenario: Executing dry-run pre-flight check
- **WHEN** a client submits `POST /api/v1/rules/dry-run` with candidate commands and target device ID
- **THEN** the system evaluates the commands against the active rule engine without executing them on any device and returns the action verdict (`ALLOW`, `BLOCK`, `REQUIRE_APPROVAL`), matched rule IDs, and risk score

#### Scenario: Synchronizing rules between DB and filesystem
- **WHEN** an operator invokes `POST /api/v1/rules/sync`
- **THEN** the system triggers `RuleSyncService` to synchronize database rule rows with disk YAML files and returns the synchronization summary

### Requirement: Agent Chat Gateway and LLM Stream Proxy
The system SHALL provide an asynchronous streaming LLM gateway endpoint at `POST /api/v1/agent/chat` adhering to the `text/event-stream` (Server-Sent Events) protocol. The gateway SHALL read operator-specified or configured LLM parameters (API endpoint, API key, model name), dynamically assemble domain system prompts tailored to the requested agent mode (`single` for Unified Infrastructure SRE Specialist or `dual` for Network Specialist / Host Specialist), inject live infrastructure inventory (`DeviceAsset`), accept a list of enabled SRE `skills` (`bgp-inspection`, `docker-sandbox-exec`, `rollback-synthesis`, `linux-firewall-audit`) and dynamically inject corresponding domain instructions and operational constraints into the system prompt, provide standard JSON tool schemas (`tools`) to the upstream model, stream tool calling events (`event: tool_call`, `event: tool_result`) and ticket creation events (`event: ticket`) alongside incremental token deltas (`event: delta`), extract candidate commands emitted in markdown blocks, evaluate them in real time against the security `RuleEngine` to yield deterministic security gate events (`ALLOW`, `REQUIRE_APPROVAL`, `BLOCK`), and persist completed conversation turns, tool calls, and audit logs in PostgreSQL.

#### Scenario: Streaming chat response in Single Agent mode
- **WHEN** client posts a chat request with `message`, `agent_mode: "single"`, and valid LLM configuration to `POST /api/v1/agent/chat`
- **THEN** the system injects the Unified SRE Specialist system prompt and active managed device inventory, initiates an asynchronous streaming request to the upstream LLM `/chat/completions` endpoint, and emits `event: delta` SSE frames with incremental content tokens

#### Scenario: Streaming chat response in Dual Agent mode
- **WHEN** client posts a chat request with `message`, `agent_mode: "dual"`, and valid LLM configuration to `POST /api/v1/agent/chat`
- **THEN** the system determines the target domain role (`net` for network switches or `svr` for Linux hosts), injects the corresponding specialist persona and active assets, and emits `event: meta` with role attribution followed by `event: delta` content tokens

#### Scenario: Streaming tool call and tool result events
- **WHEN** the upstream LLM decides to call a tool such as `execute_diagnostic_cmd` or `create_change_ticket`
- **THEN** the gateway emits an `event: tool_call` SSE frame containing `tool_name` and `arguments`, executes the tool function, emits an `event: tool_result` SSE frame with the execution outcome, and resumes LLM streaming

#### Scenario: Streaming change ticket event
- **WHEN** a change ticket is created by the Agent via tool calling
- **THEN** the gateway emits an `event: ticket` SSE frame containing the created `trace_id`, `device_id`, `commands_count`, and pending approval status

#### Scenario: Intercepting dangerous command in LLM stream
- **WHEN** the LLM response contains an executable command that violates high-risk or destructive security rules (such as `rm -rf /` or `reload`)
- **THEN** the backend rule engine intercepts the command prior to completion, emits an `event: gate` SSE frame with `verdict: "BLOCK"` or `verdict: "REQUIRE_APPROVAL"`, records an audit log entry in PostgreSQL, and prevents silent execution

#### Scenario: Chat streaming with persisted session context
- **WHEN** a client submits `POST /api/v1/agent/chat` with an existing `session_id`
- **THEN** the system retrieves prior session context from `chat_messages`, injects recent turns into the LLM prompt, emits `session_id` in `event: meta`, and automatically commits the new user prompt, assistant response, and gate status to `chat_messages` upon stream completion.

#### Scenario: Chat streaming without session ID creates new session
- **WHEN** a client submits `POST /api/v1/agent/chat` without a `session_id`
- **THEN** the system generates a new `ChatSession` record, extracts a concise title from the initial prompt, emits the new `session_id` in `event: meta`, and persists the message turn to the newly created session.

#### Scenario: Dynamic injection of enabled SRE skills
- **WHEN** a client submits `POST /api/v1/agent/chat` with `skills: ["rollback-synthesis", "bgp-inspection"]`
- **THEN** the system incorporates specific guidance for BGP neighbor inspection and mandatory Saga rollback compensation into the LLM system prompt before dispatching to the model

### Requirement: AI Chat Session Lifecycle Management
The system SHALL provide RESTful endpoints under `/api/v1/agent/sessions` for querying, inspecting, updating, and deleting persistent AI chat sessions and their message history.

#### Scenario: Listing chat sessions
- **WHEN** a client sends `GET /api/v1/agent/sessions` with optional pagination parameters
- **THEN** the system returns a paginated list of sessions ordered by `updated_at` descending, including ID, title, agent mode, message count, and last active timestamp.

#### Scenario: Retrieving session details and message history
- **WHEN** a client sends `GET /api/v1/agent/sessions/{session_id}`
- **THEN** the system returns the session metadata along with its chronological list of `chat_messages` formatted with sequence, role, content, and extra metadata.

#### Scenario: Updating session title
- **WHEN** a client sends `PATCH /api/v1/agent/sessions/{session_id}` with a new title
- **THEN** the system updates `chat_sessions.title` and returns the updated session model with HTTP status 200.

#### Scenario: Deleting chat session
- **WHEN** a client sends `DELETE /api/v1/agent/sessions/{session_id}`
- **THEN** the system deletes the session, cascades deletion to all associated `chat_messages`, and returns HTTP status 204 No Content.

### Requirement: Collector Templates File Discovery and Inspection API
The system SHALL expose RESTful endpoints under `/api/v1/collectors` allowing clients to query, list, and inspect file-driven collector templates discovered in the `collectors/` directory. The list endpoint SHALL return metadata for all valid templates including template name, target platform, description, command count, and source file name. The detail endpoint SHALL return the complete template structure including the full list of commands with resolved timeouts, criticality flags, and descriptions.

#### Scenario: Listing all available collector templates
- **WHEN** a client submits a GET request to `/api/v1/collectors`
- **THEN** the system SHALL scan the `collectors/` directory on disk, parse all YAML files, and return an HTTP 200 response with a JSON array of template summaries, ordered deterministically.

#### Scenario: Retrieving detailed information for a specific collector template
- **WHEN** a client submits a GET request to `/api/v1/collectors/{name}` with an existing template identifier (e.g. `cisco-default-inspection`)
- **THEN** the system SHALL return an HTTP 200 response containing the template details, including full metadata, default timeout, and the list of commands with their individual timeout and criticality settings.

#### Scenario: Requesting a non-existent collector template
- **WHEN** a client submits a GET request to `/api/v1/collectors/{name}` for a template that does not exist in the `collectors/` directory
- **THEN** the system SHALL return an HTTP 404 Not Found error with a clear error message.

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



