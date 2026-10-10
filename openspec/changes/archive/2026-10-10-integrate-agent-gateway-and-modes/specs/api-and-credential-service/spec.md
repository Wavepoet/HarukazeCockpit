# Spec Delta

## ADDED Requirements

### Requirement: Agent Chat Gateway and LLM Stream Proxy
The system SHALL provide an asynchronous streaming LLM gateway endpoint at `POST /api/v1/agent/chat` adhering to the `text/event-stream` (Server-Sent Events) protocol. The gateway SHALL read operator-specified or configured LLM parameters (API endpoint, API key, model name), dynamically assemble domain system prompts tailored to the requested agent mode (`single` for Unified Infrastructure SRE Specialist or `dual` for Network Specialist / Host Specialist), inject live infrastructure inventory (`DeviceAsset`), stream reasoning and narrative tokens incrementally to the client, extract candidate commands emitted in markdown blocks, and evaluate them in real time against the security `RuleEngine` to yield deterministic security gate events (`ALLOW`, `REQUIRE_APPROVAL`, `BLOCK`) and audit logs.

#### Scenario: Streaming chat response in Single Agent mode
- **WHEN** client posts a chat request with `message`, `agent_mode: "single"`, and valid LLM configuration to `POST /api/v1/agent/chat`
- **THEN** the system injects the Unified SRE Specialist system prompt and active managed device inventory, initiates an asynchronous streaming request to the upstream LLM `/chat/completions` endpoint, and emits `event: delta` SSE frames with incremental content tokens

#### Scenario: Streaming chat response in Dual Agent mode
- **WHEN** client posts a chat request with `message`, `agent_mode: "dual"`, and valid LLM configuration to `POST /api/v1/agent/chat`
- **THEN** the system determines the target domain role (`net` for network switches or `svr` for Linux hosts), injects the corresponding specialist persona and active assets, and emits `event: meta` with role attribution followed by `event: delta` content tokens

#### Scenario: Intercepting dangerous command in LLM stream
- **WHEN** the LLM response contains an executable command that violates high-risk or destructive security rules (such as `rm -rf /` or `reload`)
- **THEN** the backend rule engine intercepts the command prior to completion, emits an `event: gate` SSE frame with `verdict: "BLOCK"` or `verdict: "REQUIRE_APPROVAL"`, records an audit log entry in PostgreSQL, and prevents silent execution
