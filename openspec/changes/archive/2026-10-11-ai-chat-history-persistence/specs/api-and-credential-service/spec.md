# Spec Delta

## MODIFIED Requirements

### Requirement: Agent Chat Gateway and LLM Stream Proxy
The system SHALL provide an asynchronous streaming LLM gateway endpoint at `POST /api/v1/agent/chat` adhering to the `text/event-stream` (Server-Sent Events) protocol. The gateway SHALL read operator-specified or configured LLM parameters (API endpoint, API key, model name), dynamically assemble domain system prompts tailored to the requested agent mode (`single` for Unified Infrastructure SRE Specialist or `dual` for Network Specialist / Host Specialist), inject live infrastructure inventory (`DeviceAsset`), accept an optional `session_id`, automatically retrieve conversation history from database persistence when provided or auto-generate a new session when omitted, stream reasoning and narrative tokens incrementally to the client, extract candidate commands emitted in markdown blocks, evaluate them in real time against the security `RuleEngine` to yield deterministic security gate events (`ALLOW`, `REQUIRE_APPROVAL`, `BLOCK`), and persist completed conversation turns and audit logs in PostgreSQL.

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

## ADDED Requirements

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
