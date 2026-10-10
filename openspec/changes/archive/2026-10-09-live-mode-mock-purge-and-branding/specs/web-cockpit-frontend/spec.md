# Spec Delta

## MODIFIED Requirements

### Requirement: Agent Collaborative Cockpit and Gate Morphing
The system SHALL provide an Agent Collaboration workspace featuring a natural language intent input dock, dynamic dual-agent message feeds (distinguishing Network Agent and Host Agent), code preview blocks with SHA-256 digests, typing indicator waves, and inline production security gate cards. When a gate card is presented, the system SHALL support one-click Approve or Reject actions, dynamically morphing the card into a confirmed success or blocked alert state and synchronizing the pending count in the sidebar. In Live mode, when no conversation messages exist, the workspace SHALL render an idle readiness state featuring the official hzrukaze brand geometric logo and quick action intent tags without synthetic pre-filled conversation history.

#### Scenario: Displaying idle state in Live mode
- **WHEN** user enters the Agent Collaboration workspace in Live mode with no prior messages
- **THEN** the workspace renders the official hzrukaze geometric cube brand logo, displays "双 Agent 运维交互舱就绪" readiness guidance, and displays quick intent chips without any pre-filled fake conversations

#### Scenario: Approving high-risk change gate
- **WHEN** user clicks "Approve and Release" on an inline security gate card
- **THEN** the button enters loading state, the card smoothly morphs into a green verified banner, sends the approval signal to the workflow engine, and decrements the global pending approval badge counter to zero

#### Scenario: Rejecting high-risk change gate
- **WHEN** user clicks "Reject Change" on an inline security gate card
- **THEN** the card morphs into a coral-red rejection banner, triggers audit logging of the rejected event, and cancels subsequent execution steps

### Requirement: Modular Extensible Dashboard
The system SHALL provide a modular dashboard workspace (`DashboardView`) presenting system health telemetry, active agent status, device inventory counts, pending security approvals, and real-time command execution throughput. The dashboard SHALL support modular widget placement and provide an extensible slot architecture allowing custom widgets to be declared and rendered. In Live mode, command execution throughput and network latency monitors SHALL strictly derive from real audit log records, rendering an idle state ("待命就绪 0 ops/s") when no commands have been dispatched, and custom widgets SHALL only display operator-configured cards without synthetic defaults.

#### Scenario: Viewing default telemetry widgets
- **WHEN** user navigates to the Dashboard workspace
- **THEN** the dashboard renders modular cards for Dual-Agent status, connected devices, pending gate approvals, and command execution rate with animated sparklines and stat pills

#### Scenario: Live mode idle throughput state
- **WHEN** user views the Dashboard workspace in Live mode with zero command execution audit records
- **THEN** the throughput and latency monitor renders an idle readiness card ("暂无实时命令吞吐与网络延迟数据") with status "待命就绪 (0 ops/s | 延迟: 0ms)", without hardcoded throughput bars or synthetic latency values
