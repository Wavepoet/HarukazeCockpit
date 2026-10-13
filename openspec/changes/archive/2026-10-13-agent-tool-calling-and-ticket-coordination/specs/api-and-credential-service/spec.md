# Spec Delta

## MODIFIED Requirements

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
