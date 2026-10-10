# Spec Delta

## MODIFIED Requirements

### Requirement: Cockpit Shell Layout and Rail Navigation
The system SHALL provide a persistent responsive desktop shell consisting of a collapsible left sidebar rail and a main workspace stage. The sidebar SHALL include the brand logo, SRE operator profile, a spring-animated navigation slider pill (`nav-slider-pill`) tracking the active view across 7 primary workspaces defined in `web前端页面.dio` (Dashboard, Agent Cockpit, Agent Monitor, Connection Config, Agent Permissions, Logs & Reports, Settings), an inline pending approval badge counter, and engine health status indicators. The sidebar SHALL dynamically display the agent runtime state reflecting the configured `agentMode` from `settingsStore` (`ONLINE 单核全栈` in Single Agent mode, `ONLINE 双核协同` in Dual Agent mode). The sidebar and main stage SHALL NOT place theme or runtime mode switchers directly on the sidebar footer or home stage, delegating all configurations to the Settings workspace. The sidebar SHALL automatically collapse to an icon rail on viewports 1024px or narrower while supporting manual toggle override with floating tooltip descriptions.

#### Scenario: Navigating between workspaces
- **WHEN** user clicks on any of the 7 navigation tab buttons in the sidebar
- **THEN** the spring slider pill smoothly slides to the target tab position with a 260ms spring cubic-bezier curve, the corresponding workspace panel activates, and the previous workspace unmounts or hides without page reload

#### Scenario: Responsive viewport collapse
- **WHEN** the browser viewport width decreases to 1024px or below without explicit manual toggle
- **THEN** the sidebar collapses into a 76px compact rail, hiding text labels and displaying floating tooltips on hover

#### Scenario: Displaying dynamic agent status in sidebar
- **WHEN** user views the sidebar under Single Agent mode or Dual Agent mode
- **THEN** the sidebar displays the corresponding status label matching `settingsStore.agentMode` without hardcoding "双 Agent"

### Requirement: Agent Collaborative Cockpit and Gate Morphing
The system SHALL provide an AI SRE Cockpit workspace featuring a natural language intent input dock, dynamic agent message feeds supporting both Single Agent mode (unified full-stack SRE persona) and Dual Agent mode (distinguishing Network Agent and Host Agent), code preview blocks with SHA-256 digests, typing indicator waves, and inline production security gate cards. The cockpit client SHALL stream tokens in real time from the backend `POST /api/v1/agent/chat` SSE endpoint. When a gate card is presented, the system SHALL support one-click Approve or Reject actions, dynamically morphing the card into a confirmed success or blocked alert state and synchronizing the pending count in the sidebar. When no conversation messages exist, the workspace SHALL render an idle readiness state featuring the official hzrukaze brand geometric logo and quick action intent tags adapted to the active agent mode without synthetic pre-filled conversation history.

#### Scenario: Displaying idle state in Live mode
- **WHEN** user enters the Agent Cockpit workspace with no prior messages
- **THEN** the workspace renders the official hzrukaze geometric cube brand logo, displays neutral "AI 运维交互座舱就绪" guidance, and displays quick intent chips matching the active agent mode without hardcoding "双 Agent"

#### Scenario: Streaming live LLM response
- **WHEN** user dispatches a message in the Cockpit dock
- **THEN** the client subscribes to the backend `/api/v1/agent/chat` SSE stream and renders tokens progressively with typing wave indicators until completion

#### Scenario: Approving high-risk change gate
- **WHEN** user clicks "Approve and Release" on an inline security gate card
- **THEN** the button enters loading state, the card smoothly morphs into a green verified banner, sends the approval signal to the workflow engine, and decrements the global pending approval badge counter to zero

#### Scenario: Rejecting high-risk change gate
- **WHEN** user clicks "Reject Change" on an inline security gate card
- **THEN** the card morphs into a coral-red rejection banner, triggers audit logging of the rejected event, and cancels subsequent execution steps

### Requirement: Modular Extensible Dashboard
The system SHALL provide a modular dashboard workspace (`DashboardView`) presenting system health telemetry, active agent status reflecting the configured `agentMode` (1/1 unified agent in Single Agent mode vs 2/2 dual agents in Dual Agent mode), device inventory counts, pending security approvals, and real-time command execution throughput. The dashboard SHALL support modular widget placement and provide an extensible slot architecture allowing custom widgets to be declared and rendered. In Live mode, command execution throughput and network latency monitors SHALL strictly derive from real audit log records, rendering an idle state ("待命就绪 0 ops/s") when no commands have been dispatched, and custom widgets SHALL only display operator-configured cards without synthetic defaults.

#### Scenario: Viewing default telemetry widgets
- **WHEN** user navigates to the Dashboard workspace
- **THEN** the dashboard renders modular cards for active agent status (adapting to single or dual agent mode), connected devices, pending gate approvals, and command execution rate with animated sparklines and stat pills

#### Scenario: Viewing dynamic agent telemetry in Single Agent mode
- **WHEN** user navigates to the Dashboard workspace with `agentMode` set to `single`
- **THEN** the dashboard renders the agent status card displaying `1 / 1 (全栈运维智能体 在线)`

#### Scenario: Viewing dynamic agent telemetry in Dual Agent mode
- **WHEN** user navigates to the Dashboard workspace with `agentMode` set to `dual`
- **THEN** the dashboard renders the agent status card displaying `2 / 2 (双 Agent 协同 在线)`

#### Scenario: Live mode idle throughput state
- **WHEN** user views the Dashboard workspace in Live mode with zero command execution audit records
- **THEN** the throughput and latency monitor renders an idle readiness card ("暂无实时命令吞吐与网络延迟数据") with status "待命就绪 (0 ops/s | 延迟: 0ms)", without hardcoded throughput bars or synthetic latency values

### Requirement: Centralized Settings Management
The system SHALL provide a comprehensive Settings workspace (`SettingsView`) structured into System Settings (skin selection, language preference), AI Settings (LLM API endpoint, API key, model selection, skill switches, MCP servers), Agent Strategy Settings (Agent architecture mode selection between Single Agent and Dual Agent, collaboration mode, reflection depth, risk approval thresholds), and Other Settings (monitoring probe interval, log retention), without any mock runtime toggles.

#### Scenario: Switching Agent Architecture Mode
- **WHEN** user selects Single Agent mode or Dual Agent mode in the Settings workspace
- **THEN** `settingsStore.agentMode` updates reactively and persists to `localStorage`, and the sidebar, dashboard, and cockpit dynamically re-render their labels and telemetry cards

#### Scenario: Configuring LLM API and skills in Settings
- **WHEN** user updates the LLM API endpoint, model name, and toggles custom skills in the AI Settings tab
- **THEN** the settings store persists the configuration and passes updated values to backend chat requests without requiring page reload
