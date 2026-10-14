# agent-orchestration-and-tools Specification

## Purpose

Defines the autonomous Agent ReAct execution runtime, tool calling registry, safe device diagnostic commands, infrastructure change ticket generation, and multi-agent coordinator delegation for hzrukazeCockpit.

## Requirements

### Requirement: Agent ReAct Tool Calling Runtime and Function Dispatch
The system SHALL provide an autonomous Agent ReAct runtime supporting standard tool calling schemas (`tools` and `tool_calls`). When the upstream LLM returns one or more tool calls, the runtime SHALL interrupt stream emission, dispatch tool execution to corresponding registered Python tool functions, capture outputs and errors, serialize structured tool results into the message context with `role: "tool"`, and trigger follow-up reasoning until the model generates its final response or reaches maximum recursion iterations (default 5).

#### Scenario: Agent invokes read-only diagnostic tool
- **WHEN** the LLM decides to inspect a device and emits a tool call for `execute_diagnostic_cmd` with `device_id` and command arguments
- **THEN** the runtime executes the diagnostic command on the target device via the adapter layer, injects the real stdout result back to the model, and allows the model to analyze the output in subsequent turns

#### Scenario: Agent encounters tool error and recovers reasoning
- **WHEN** a tool execution fails due to device timeout or network error
- **THEN** the runtime captures the error, formats an informative JSON tool response with error details, feeds it back to the LLM, and allows the Agent to explain the failure or attempt alternate diagnostics without crashing the session

### Requirement: Device Diagnostic Tools with Security Pre-flight
The system SHALL provide read-only device diagnostic tools (`query_devices`, `execute_diagnostic_cmd`, `collect_device_snapshot`) for Agent inspection. Any candidate command passed to `execute_diagnostic_cmd` SHALL be evaluated by `RuleEngine` prior to execution. If the rule engine arbitrates the command as `BLOCK` or `REQUIRE_APPROVAL` (non-read-only or dangerous write operation), the tool SHALL reject immediate execution and instruct the Agent that state-altering commands must be proposed via `create_change_ticket`.

#### Scenario: Executing safe read-only command
- **WHEN** the Agent calls `execute_diagnostic_cmd` with a read-only command such as `docker network ls` or `show ip bgp summary`
- **THEN** the rule engine validates the command as `ALLOW`, the adapter executes the command on the target device, and the tool returns output to the Agent

#### Scenario: Intercepting dangerous command in tool invocation
- **WHEN** the Agent attempts to invoke `execute_diagnostic_cmd` with a mutating or prohibited command such as `rm -rf /` or `systemctl restart network`
- **THEN** the rule engine intercepts the command, rejects direct execution, and returns a policy error instructing the Agent to create a change ticket instead

### Requirement: Infrastructure Change Ticket Generation
The system SHALL provide a tool `create_change_ticket` enabling the Agent to formalize remediation and configuration proposals into persistent change tickets. The tool SHALL invoke `RunService.create_run()`, persist a `ChangeRun` record in PostgreSQL with a unique `trace_id`, register rollback commands, and initialize the Temporal `DeviceChangeWorkflow` in `AWAITING_APPROVAL` status, returning ticket metadata (`trace_id`, `device_id`, `commands_count`, `status`) to the Agent.

#### Scenario: Creating change ticket from remediation plan
- **WHEN** the Agent concludes diagnosis and calls `create_change_ticket` with target `device_id`, `title`, candidate `commands`, and `rollback_commands`
- **THEN** the system generates a `ChangeRun` in PostgreSQL, starts the Temporal workflow, registers the change in the pending approval queue, and returns the ticket summary

#### Scenario: Change ticket linked to Temporal workflow
- **WHEN** a change ticket is created by the Agent
- **THEN** the resulting `trace_id` SHALL be queryable via `/api/v1/runs/{trace_id}` and visible in the Cockpit Workflow Monitor view for operator sign-off

### Requirement: Architect Coordinator and Multi-Agent Delegation
The system SHALL provide a multi-agent Coordinator protocol enabling the Master/Architect Agent to delegate domain-specific subtasks to specialized sub-agents. The Coordinator SHALL expose `delegate_subagent_task` with target role (`server` or `network`), target `device_id`, and `task_description`. When invoked, the Coordinator SHALL spawn or route to a dedicated specialist session, execute domain-tailored reasoning, and return the specialist's diagnostic findings and recommendations back to the Architect Agent.

#### Scenario: Delegating server diagnostic subtask to Server Agent
- **WHEN** the Architect Agent encounters a host container networking problem and invokes `delegate_subagent_task` with `role: "server"`
- **THEN** the Coordinator routes the subtask to the Server Specialist Agent, executes host diagnostics, and returns detailed socket and container observations to the Architect Agent

#### Scenario: Delegating network diagnostic subtask to Network Agent
- **WHEN** the Architect Agent encounters a BGP route flap or VLAN mismatch and invokes `delegate_subagent_task` with `role: "network"`
- **THEN** the Coordinator routes the subtask to the Network Specialist Agent, executes switch diagnostics, and returns interface and routing table findings to the Architect Agent

### Requirement: Specialized SRE Domain Skills Registry and Dynamic Prompt Mounting
The system SHALL provide a rich registry of specialized SRE domain skills for Linux server administration and network device management. During agent session initialization and chat turn assembly, the system SHALL dynamically assemble all active skills (including built-in skills and user-imported skills) into the Agent's system prompt instructions section `[已挂载激活的专属运维技能包 (Active SRE Skills)]`.

#### Scenario: Agent reasoning with mounted Linux and network skills
- **WHEN** an operator enables domain skills such as `linux-host-diagnostics` and `network-troubleshooter` and chats with the Agent
- **THEN** the Agent's system prompt incorporates the concrete diagnostic procedures and rules from these skills, guiding the Agent to systematically execute corresponding read-only diagnostics.

#### Scenario: Mounting custom uploaded skill
- **WHEN** an operator uploads a custom markdown skill file via Web and sends an instruction
- **THEN** the custom skill instructions are passed to the chat gateway and mounted into the Agent's runtime prompt context.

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

