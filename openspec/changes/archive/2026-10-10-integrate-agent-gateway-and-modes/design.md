# Design

## Context

See `proposal.md` for background and motivation. The system currently features a pure Live transport architecture connected to FastAPI (`:8000`) and PostgreSQL, with `RuleEngine` in `src/backend/app/rules/engine.py` and device inventory in `src/backend/app/models/device.py`. The frontend uses Pinia stores (`settingsStore`, `chatStore`, `deviceStore`) and Vue 3 reactive views.

## Goals / Non-Goals

**Goals:**
- Provide an asynchronous, streaming FastAPI gateway endpoint (`POST /api/v1/agent/chat`) using `httpx.AsyncClient` that proxies requests to any OpenAI/DeepSeek-compatible `/chat/completions` provider.
- Dynamically inject active PostgreSQL infrastructure inventory (`DeviceAsset`), active Skills, and tailored system prompts based on the selected `agent_mode` (`single` vs `dual`).
- Automatically extract candidate commands from LLM code blocks and evaluate them against `RuleEngine`, emitting deterministic security gate events (`REQUIRE_APPROVAL` / `BLOCK`).
- Support true dynamic mode switching in the frontend (`settingsStore.agentMode`), decoupling sidebar, dashboard, and cockpit from hardcoded dual-agent assumptions.
- Stream tokens incrementally into `chatStore.messages` for an authentic typewriter interaction.

**Non-Goals:**
- Heavy framework dependencies: We will not introduce LangChain, LlamaIndex, or proprietary vendor SDKs; native asynchronous `httpx` streaming provides minimal footprint, zero lock-in, and microsecond overhead.
- Automated unsolicited device writes: LLM outputs remain recommendations and candidate scripts; actual device dispatch strictly requires operator execution or approval.

## Decisions

### 1. Backend Gateway (Option B) vs Direct Browser LLM Invocations (Option A)
- **Choice**: Backend Gateway via FastAPI (`POST /api/v1/agent/chat`).
- **Rationale**: Direct browser requests face CORS issues on various private/local LLM deployments (e.g. self-hosted Ollama or vLLM), cannot securely access backend `RuleEngine` before streaming output, and fail to record comprehensive audit logs in PostgreSQL. The backend proxy isolates security enforcement and unifies auditing.
- **Alternatives Considered**: Browser direct `fetch()` to LLM. Rejected due to CORS limitations, credential exposure in browser network inspector, and inability to enforce server-side security checks.

### 2. Upstream Protocol: Standard OpenAI `/chat/completions` SSE Stream
- **Choice**: Standard HTTP `POST {endpoint}/chat/completions` with `stream: true`, `Authorization: Bearer {api_key}`, and payload `{model, messages, stream: true}`.
- **Rationale**: Supported uniformly by DeepSeek, OpenAI, Azure, Qwen, Ollama, OpenRouter, and local gateways.
- **Alternatives Considered**: WebSocket for LLM streaming. Rejected because standard SSE (`text/event-stream`) is simpler, stateless, and naturally aligned with HTTP request/response semantics.

### 3. Server-Sent Events (SSE) Protocol Specification
The endpoint `POST /api/v1/agent/chat` emits four structured event types:
1. `event: meta` -> `{"agent_role": "unified" | "net" | "svr", "agent_name": string, "target_device": string}` (emitted once at start).
2. `event: delta` -> `{"content": string}` (emitted per token).
3. `event: gate` -> `{"gate_id": string, "verdict": "ALLOW" | "REQUIRE_APPROVAL" | "BLOCK", "risk_level": string, "matched_rule": string, "command": string}` (emitted when code block matches security criteria).
4. `event: done` -> `{"finish_reason": "stop" | "error", "error_message"?: string}`.

### 4. Dynamic Single vs Dual Agent Prompt Assembly
- **Single Agent Mode (`single`)**:
  - Persona: "hzrukazeCockpit 全栈基础设施 SRE 智能体".
  - Knowledge: Unified expertise spanning Linux host internals, systemd, iptables, and Cisco IOS/Huawei VRP network configurations.
- **Dual Agent Mode (`dual`)**:
  - Persona: Collaborative specialists ("网络设备专精 Agent" for Cisco/Huawei/Arista switches, "服务器主机专精 Agent" for Linux nodes).
  - Coordinator routing: Inspects user intent or `@tag` to dispatch primary narrative and cross-domain handoff.

## Risks / Trade-offs

- **[Risk: Upstream LLM Endpoint Timeout / Connection Refusal]** → Mitigation: Catch `httpx.RequestError` and `httpx.HTTPStatusError`, emit `event: done` with descriptive error payload ("无法连接到指定的大模型端点，请检查 API Key 与 Endpoint 设置"), and log warning.
- **[Risk: LLM Hallucinating Dangerous Commands]** → Mitigation: Deterministic post-processing: all generated code blocks are scanned against `RuleEngine.evaluate_command()`. Destructive commands (e.g., `rm -rf /`, `reload`, `format`) are intercepted immediately, generating red block alerts or interactive approval gates before execution.
- **[Risk: Token Consumption Costs]** → Mitigation: Prompts are compact, injecting only active devices without dumping gigabytes of raw logs.
