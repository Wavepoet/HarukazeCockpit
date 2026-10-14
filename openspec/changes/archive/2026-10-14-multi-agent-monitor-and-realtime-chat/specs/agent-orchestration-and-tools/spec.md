# Spec Delta: agent-orchestration-and-tools

## ADDED Requirements

### Requirement: Fine-Grained Real-Time SSE Telemetry Stream
The Agent ReAct runtime (`stream_chat`) SHALL emit fine-grained streaming frames across the execution lifecycle. Specifically:
1. When a tool call is identified, the runtime SHALL emit `event: tool_start` containing the tool name, parsed arguments, target device, and unique call identifier before starting tool execution.
2. When a subagent delegation (`delegate_subagent_task`) begins, the runtime SHALL stream reasoning tokens and execution telemetry via `event: subagent_delta` or `event: subagent_status` rather than blocking the upstream connection until completion.
3. Upon tool completion, the runtime SHALL emit `event: tool_result` containing output status, execution duration, and structured return data.

#### Scenario: Emission of tool_start prior to dispatch
- **WHEN** the LLM requests a tool call (e.g. `execute_diagnostic_cmd`)
- **THEN** `AgentRuntime` yields an `event: tool_start` SSE frame immediately before executing the diagnostic command on the target asset

#### Scenario: Streaming subagent delegation telemetry
- **WHEN** the Architect Agent invokes `delegate_subagent_task`
- **THEN** the coordinator delegates the task using stream mode and yields subagent reasoning progress frames to the client without blocking
