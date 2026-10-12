# Spec Delta

## MODIFIED Requirements

### Requirement: Device Asset Management and Zero-Knowledge Credential Registration
The system SHALL provide REST endpoints for registering, listing, viewing, updating, and deleting device assets. When device registration or update includes authentication credentials (such as password, SSH private key, or enable password), the system SHALL store these credentials exclusively in OpenBao KV-v2 vault storage under a dedicated path, storing only the opaque vault path reference `credential_ref` in PostgreSQL. All API responses returning device information SHALL strictly omit credential secrets. The system SHALL provide a `PATCH /api/v1/devices/{device_id}` endpoint to update device fields, collection templates, tags metadata, and optionally rotate credentials. The system SHALL provide a `POST /api/v1/devices/{device_id}/test-connection` endpoint to test reachability and authentication against managed devices; the probe routine SHALL encapsulate all credential retrieval and network handshake exceptions, reliably commit the resulting device status (`online` or `unreachable`) to PostgreSQL, and return a unified response containing `device_id`, `status`, `is_alive`, `success`, `latency_ms`, and `message`.

#### Scenario: Registering device asset with inline credentials
- **WHEN** an operator submits `POST /api/v1/devices` with device details and inline credentials (username and password or private_key)
- **THEN** the system stores the credentials in OpenBao, persists the asset record in PostgreSQL referencing the OpenBao path, and returns a 201 response containing device details without any password or private key fields

#### Scenario: Listing and retrieving device assets
- **WHEN** an operator requests `GET /api/v1/devices` or `GET /api/v1/devices/{device_id}`
- **THEN** the system returns device metadata including name, IP address, port, platform, category, status, and credential_ref, strictly omitting any plaintext secrets or private keys

#### Scenario: Updating device configuration via PATCH
- **WHEN** an operator submits a `PATCH /api/v1/devices/{device_id}` request with updated fields (such as name, IP, port, category, collector_template, or tags) and optional new credentials
- **THEN** the system verifies device existence, updates the metadata in PostgreSQL, writes new credentials into OpenBao if provided, and returns the updated device response with status 200 without exposing credentials

#### Scenario: Testing connection with missing or invalid credentials
- **WHEN** a client calls `POST /api/v1/devices/{device_id}/test-connection` on a device with invalid or missing credentials in OpenBao
- **THEN** the system handles the exception gracefully, sets the device status to `unreachable` in PostgreSQL, commits the transaction, and returns HTTP 200 with `success: false`, `is_alive: false`, `status: "unreachable"`, and an informative error message

#### Scenario: Testing connection with reachable device
- **WHEN** a client calls `POST /api/v1/devices/{device_id}/test-connection` on a reachable device with valid credentials
- **THEN** the system verifies the live handshake, updates the device status to `online` in PostgreSQL, commits the transaction, and returns HTTP 200 with `success: true`, `is_alive: true`, `status: "online"`, and measured `latency_ms`

### Requirement: Agent Chat Gateway and LLM Stream Proxy
The system SHALL provide an asynchronous streaming LLM gateway endpoint at `POST /api/v1/agent/chat` adhering to the `text/event-stream` (Server-Sent Events) protocol. The gateway SHALL read operator-specified or configured LLM parameters (API endpoint, API key, model name), dynamically assemble domain system prompts tailored to the requested agent mode (`single` for Unified Infrastructure SRE Specialist or `dual` for Network Specialist / Host Specialist), inject live infrastructure inventory (`DeviceAsset`), accept a list of enabled SRE `skills` (`bgp-inspection`, `docker-sandbox-exec`, `rollback-synthesis`, `linux-firewall-audit`) and dynamically inject corresponding domain instructions and operational constraints into the system prompt, accept an optional `session_id`, automatically retrieve conversation history from database persistence when provided or auto-generate a new session when omitted, stream reasoning and narrative tokens incrementally to the client, extract candidate commands emitted in markdown blocks, evaluate them in real time against the security `RuleEngine` to yield deterministic security gate events (`ALLOW`, `REQUIRE_APPROVAL`, `BLOCK`), and persist completed conversation turns and audit logs in PostgreSQL.

#### Scenario: Streaming chat response in Single Agent mode
- **WHEN** client posts a chat request with `message`, `agent_mode: "single"`, and valid LLM configuration to `POST /api/v1/agent/chat`
- **THEN** the system injects the Unified SRE Specialist system prompt and active managed device inventory, initiates an asynchronous streaming request to the upstream LLM `/chat/completions` endpoint, and emits `event: delta` SSE frames with incremental content tokens

#### Scenario: Streaming chat response in Dual Agent mode
- **WHEN** client posts a chat request with `message`, `agent_mode: "dual"`, and valid LLM configuration to `POST /api/v1/agent/chat`
- **THEN** the system determines the target domain role (`net` for network switches or `svr` for Linux hosts), injects the corresponding specialist persona and active assets, and emits `event: meta` with role attribution followed by `event: delta` content tokens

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
