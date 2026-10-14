# Spec Delta: web-cockpit-frontend

## ADDED Requirements

### Requirement: Real-Time Chat Command Telemetry Block
The Web Cockpit chat stream SHALL render real-time interactive command terminal blocks when tools are invoked during an Agent conversation. Upon receiving an `event: tool_start` frame, the chat container SHALL immediately render an execution card displaying the target device, executing command, and a live running spinner status. Upon receiving the corresponding `event: tool_result` frame, the block SHALL immediately update with the execution duration and format stdout/stderr in a scrollable terminal container without requiring full turn completion.

#### Scenario: Real-time command block renders before completion
- **WHEN** an AI Agent emits a `tool_start` event with a diagnostic command
- **THEN** the UI immediately displays a dedicated command execution card with `running` status and does not wait for turn termination

#### Scenario: Real-time command block updates upon result
- **WHEN** the backend emits a `tool_result` event for the running command
- **THEN** the execution card transitions to `completed` or `error` and displays the formatted terminal output

### Requirement: Contextual Multi-Agent Collaboration Drawer
The chat view (`AgentCockpitView`) SHALL provide a contextual collaboration drawer. The drawer toggle action in the chat header SHALL remain completely hidden by default when no multi-agent orchestration workflow is active. When a multi-agent orchestration turn is detected or triggered, the header SHALL dynamically reveal an active collaboration badge button. When clicked, the system SHALL expand a right-hand timeline panel displaying the 4-stage lifecycle (Planner, Auditor, Specialists, Inspector).

#### Scenario: Collaboration toggle is hidden during standard chat
- **WHEN** the user is engaged in standard single-turn Q&A without multi-agent delegation
- **THEN** no drawer toggle button is rendered in the chat header

#### Scenario: Collaboration toggle appears and expands timeline
- **WHEN** an orchestration event or specialist delegation is initiated in the conversation
- **THEN** the chat header displays an active orchestration button, and clicking it slides out the right-side multi-agent stage timeline

### Requirement: Multi-Agent Collaboration Matrix and Telemetry Console SubTab
In `AgentMonitorView`, the system SHALL provide a dedicated peer sub-tab `多Agent态势大屏` (`agent-screen`) at the same hierarchy level as existing sub-tabs (`workflow`, `alerts`, `manual`) without altering the layout or functionality of existing sub-tabs. The screen SHALL comprise:
1. **Top Matrix**: A real-time visual collaboration pipeline tracking status, execution time, and active pulse badges for the 4 roles: 策划师 (Planner), 审计师 (Auditor), 专科Agent (Specialist Pool), and 检查Agent (Inspector).
2. **Bottom Console**: A live telemetry console displaying real-time agent reasoning, audit logs, and diagnostic command executions, supporting role-based filtering, auto-scroll toggle, and text search.

#### Scenario: Selecting the Multi-Agent Monitor SubTab
- **WHEN** the operator clicks the `多Agent态势大屏` sub-tab capsule
- **THEN** the view renders the collaboration status matrix and live telemetry console while preserving other tabs unchanged

#### Scenario: Role filtering in the Telemetry Console
- **WHEN** the operator selects a role filter (e.g., `审计师 (Auditor)`) in the live telemetry console
- **THEN** the console dynamically filters the log stream to display only messages matching the selected agent identity
