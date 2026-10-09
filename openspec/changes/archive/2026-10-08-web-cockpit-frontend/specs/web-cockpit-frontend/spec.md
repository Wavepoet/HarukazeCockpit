# Spec Delta

## Purpose

Provides a production-grade Web Cockpit frontend interface for SRE and network engineers, delivering dual-skin visual themes, interactive agent collaboration, long-running workflow approvals, asset health inspection, full-duplex interactive terminal with live command defusal, security rule simulation, and seamless Mock/Live dual-mode operation.

## ADDED Requirements

### Requirement: Cockpit Shell Layout and Rail Navigation
The system SHALL provide a persistent responsive desktop shell consisting of a collapsible left sidebar rail and a main workspace stage. The sidebar SHALL include the brand logo, SRE operator profile, a spring-animated navigation slider pill (`nav-slider-pill`) tracking the active view across 6 primary workspaces, an inline pending approval badge counter, and engine health status indicators. The sidebar SHALL automatically collapse to an icon rail on viewports 1024px or narrower while supporting manual toggle override with floating tooltip descriptions.

#### Scenario: Navigating between workspaces
- **WHEN** user clicks on any navigation tab button in the sidebar
- **THEN** the spring slider pill smoothly slides to the target tab position with a 260ms spring cubic-bezier curve, the corresponding workspace panel activates, and the previous workspace unmounts or hides without page reload

#### Scenario: Responsive viewport collapse
- **WHEN** the browser viewport width decreases to 1024px or below without explicit manual toggle
- **THEN** the sidebar collapses into a 76px compact rail, hiding text labels and displaying floating tooltips on hover

### Requirement: Dual Skin System with Shared Layout
The system SHALL support dynamic zero-reload skin switching between Warm Dashboard (`warm`, default) and Notion Minimalist (`notion`) via CSS variable tokens injected on the root element. Both skins SHALL strictly share the identical structural layout, sidebar collapsible rail, and spring slider animations, changing only background palettes, card surfaces, borders, font alignments, and semantic accent colors.

#### Scenario: Switching from Warm to Notion skin
- **WHEN** user clicks the theme switch toggle in the sidebar footer
- **THEN** the system updates the root container `data-theme` attribute to `notion`, switching the background to `#f7f6f3`, card backgrounds to clean white, borders to subtle gray `#e5e7eb`, and primary accent to signature crimson `#eb5757`, while maintaining current navigation state and layout dimensions

#### Scenario: Persisting skin preference
- **WHEN** user selects a skin theme and refreshes the browser
- **THEN** the system reads the persisted preference from local storage and restores the chosen skin immediately during initialization

### Requirement: Agent Collaborative Cockpit and Gate Morphing
The system SHALL provide an Agent Collaboration workspace featuring a natural language intent input dock, dynamic dual-agent message feeds (distinguishing Network Agent and Host Agent), code preview blocks with SHA-256 digests, typing indicator waves, and inline production security gate cards. When a gate card is presented, the system SHALL support one-click Approve or Reject actions, dynamically morphing the card into a confirmed success or blocked alert state and synchronizing the pending count in the sidebar.

#### Scenario: Approving high-risk change gate
- **WHEN** user clicks "Approve and Release" on an inline security gate card
- **THEN** the button enters loading state, the card smoothly morphs into a green verified banner, sends the approval signal to the workflow engine, and decrements the global pending approval badge counter to zero

#### Scenario: Rejecting high-risk change gate
- **WHEN** user clicks "Reject Change" on an inline security gate card
- **THEN** the card morphs into a coral-red rejection banner, triggers audit logging of the rejected event, and cancels subsequent execution steps

### Requirement: Workflow Execution Pipeline and Approval Queue
The system SHALL provide an execution and approvals workspace visualizing Temporal Saga multi-step timelines (pre-snapshot, rule check, manual approval, dispatch, and rollback compensation). The workspace SHALL display pending approval queues with elapsed duration timers, support operator-confirmed cascading rollback triggers, and listen to Server-Sent Events (`/api/v1/runs/{trace_id}/events`) to advance pipeline nodes in real time.

#### Scenario: Real-time progress updates via SSE
- **WHEN** the backend workflow emits an SSE `progress` event with updated step status
- **THEN** the frontend pipeline timeline immediately highlights the completed step node, draws the connecting progress line, and activates the next execution node with a pulse animation

#### Scenario: Operator rollback confirmation modal
- **WHEN** a workflow fails and requires manual compensation
- **THEN** the system presents a cascading rollback confirmation modal displaying snapshot hash comparisons and only initiates `confirm_rollback` upon explicit operator confirmation

### Requirement: Asset Inventory and Snapshot Inspections
The system SHALL render a managed device inventory grid supporting Linux servers, Cisco IOS, Huawei VRP, and Arista EOS switches. Each device card SHALL display real-time connectivity status, CPU/Memory telemetry dials, BGP peer session status, an immediate connection probe button, and a trigger for custom inspection command sets (`InspectionCommandSet`) with diff comparison viewing.

#### Scenario: Probing device connection
- **WHEN** user triggers "Test Connection" on a device card
- **THEN** the system executes the probe against `/api/v1/devices/{id}/test-connection` and displays a pulse badge with round-trip latency and SSH handshake confirmation

#### Scenario: Triggering inspection snapshot
- **WHEN** user triggers "Collect Snapshot" on a device card
- **THEN** the system invokes snapshot collection, returns the SHA-256 fingerprint, and updates the latest backup timestamp

### Requirement: Web-PTY Interactive Terminal with Live Defusal
The system SHALL integrate an interactive terminal powered by `@xterm/xterm` connected to `/ws/v1/devices/{device_id}/terminal`. The terminal SHALL support full-duplex character streaming, debounced window resize frames (`{"type": "resize", "cols": int, "rows": int}`), and asciinema session recording indicators. Upon receiving a blocked command defusal response from the server, the terminal SHALL immediately render a bright-red critical defusal warning banner and echo a remote `SIGINT` interruption.

#### Scenario: Intercepting dangerous command in terminal
- **WHEN** user types a blocked command such as `rm -rf /` or `write erase` and presses Enter in the terminal
- **THEN** the terminal displays a bold red `[hzrukaze Cockpit] CRITICAL DEFUSAL` warning banner, prevents command dispatch on the remote host, and echoes Ctrl+C without terminating the WebSocket session

#### Scenario: Resizing terminal window
- **WHEN** the browser window or terminal container is resized
- **THEN** the terminal fit addon recalculates columns and rows and transmits a JSON resize control frame over the WebSocket connection

### Requirement: Security Rules Management and Dry-Run Simulator
The system SHALL provide a security rule management interface displaying active command and code audit rules with risk levels (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) and verdict actions (`ALLOW`, `REQUIRE_APPROVAL`, `BLOCK`). The workspace SHALL support inline rule editing, database-to-YAML and YAML-to-database synchronization triggers, and a zero-side-effect Dry-Run simulation workbench where operators can test arbitrary command sets for rule match verdicts.

#### Scenario: Simulating dry-run command batch
- **WHEN** user enters a list of candidate CLI commands into the Dry-Run workbench and clicks "Run Simulation"
- **THEN** the system invokes `/api/v1/rules/dry-run` and renders a comprehensive arbitration report showing overall verdict, highest risk level, and matched rule IDs for each command

#### Scenario: Synchronizing rules between DB and YAML
- **WHEN** user clicks "Sync DB to YAML"
- **THEN** the system posts to `/api/v1/rules/sync` with `db_to_yaml` direction, displays the count of exported rules, and refreshes the in-memory rule table

### Requirement: Audit Logs and Forensic Session Replay
The system SHALL provide an audit logs view displaying all recorded device interactions, timestamps, operator identities, target hosts, command contents, verdict actions, and execution latencies. The view SHALL include filters for blocked security incidents and provide asciinema session playback with SHA-256 fingerprint validation.

#### Scenario: Filtering blocked command audit records
- **WHEN** user toggles the "Blocked Events Only" filter in the audit workspace
- **THEN** the audit table filters exclusively for commands arbitrated as `BLOCK`, displaying matched rule details and blocking timestamps

### Requirement: Dual-Mode Transport Engine (Live and Mock)
The system SHALL provide a global transport layer supporting both Live mode (connected to FastAPI REST endpoints, SSE streams, and WebSocket gateways) and Mock mode (in-memory mock generator with simulated delays, typing wave streams, and local echo terminal). Operators SHALL be able to toggle modes via the sidebar header or have Mock mode automatically activate when backend health probes fail.

#### Scenario: Operating in offline Mock mode
- **WHEN** the application runs with Mock mode enabled
- **THEN** all 6 workspaces operate with realistic mock data, chat replies simulate streaming delays, PTY terminal echoes mock device shells with live defusal on high-risk commands, and approval flows update mock state without requiring backend network services
