# web-cockpit-frontend Specification

## Purpose
Provides a production-grade Web Cockpit frontend interface for SRE and network engineers, delivering dual-skin visual themes, interactive agent collaboration, long-running workflow approvals, asset health inspection, full-duplex interactive terminal with live command defusal, security rule simulation, and seamless Mock/Live dual-mode operation.

## Requirements

### Requirement: Cockpit Shell Layout and Rail Navigation
The system SHALL provide a persistent responsive desktop shell consisting of a collapsible left sidebar rail and a main workspace stage. The sidebar SHALL include the brand logo, SRE operator profile, a spring-animated navigation slider pill (`nav-slider-pill`) tracking the active view across 7 primary workspaces defined in `web前端页面.dio` (Dashboard, Agent Cockpit, Agent Monitor, Connection Config, Agent Permissions, Logs & Reports, Settings), an inline pending approval badge counter, and engine health status indicators. The sidebar and main stage SHALL NOT place theme or runtime mode switchers directly on the sidebar footer or home stage, delegating all configurations to the Settings workspace. The sidebar SHALL automatically collapse to an icon rail on viewports 1024px or narrower while supporting manual toggle override with floating tooltip descriptions.

#### Scenario: Navigating between workspaces
- **WHEN** user clicks on any of the 7 navigation tab buttons in the sidebar
- **THEN** the spring slider pill smoothly slides to the target tab position with a 260ms spring cubic-bezier curve, the corresponding workspace panel activates, and the previous workspace unmounts or hides without page reload

#### Scenario: Responsive viewport collapse
- **WHEN** the browser viewport width decreases to 1024px or below without explicit manual toggle
- **THEN** the sidebar collapses into a 76px compact rail, hiding text labels and displaying floating tooltips on hover

### Requirement: Dual Skin System with Shared Layout
The system SHALL support dynamic zero-reload skin switching between Warm Dashboard (`warm`, default) and Notion Minimalist (`notion`) via CSS variable tokens injected on the root element, configurable exclusively within the Settings workspace. Both skins SHALL strictly share the identical structural layout, large card radius (`--radius-2xl`), floating input dock, and frosted sidebar styling from `WebUI_demo/2`, changing only background palettes, card surfaces, borders, font alignments, and semantic accent colors without altering spatial geometry.

#### Scenario: Switching from Warm to Notion skin
- **WHEN** user selects the Notion Minimalist skin inside the Settings workspace under System Settings
- **THEN** the system updates the root container `data-theme` attribute to `notion`, switching the background to `#f7f6f3`, card backgrounds to clean white, borders to subtle gray `#e5e7eb`, and primary accent to signature crimson `#eb5757`, while strictly preserving the WebUI-2 centered floating card layout and large border radii

#### Scenario: Persisting skin preference
- **WHEN** user selects a skin theme in Settings and refreshes the browser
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
The system SHALL provide a global transport layer supporting both Live mode (connected to FastAPI REST endpoints, SSE streams, and WebSocket gateways) and Mock mode (in-memory mock generator with simulated delays, typing wave streams, and local echo terminal). When toggling from Mock to Live mode, the system SHALL automatically trigger reactive store rehydration across all active Pinia stores (`deviceStore`, `workflowStore`, `ruleStore`, `auditStore`), purge stale mock collections from memory, and query live backend endpoints. In Live mode, the frontend API client SHALL strictly return genuine backend responses without silently substituting mock data fixtures (`MOCK_WORKFLOWS`, `MOCK_AUDIT_LOGS`, `MOCK_DEVICES`) when collections are empty, displaying clear empty states instead. Operators SHALL toggle modes exclusively within the Settings workspace under System Settings or have Mock mode automatically activate when backend health probes fail.

#### Scenario: Operating in offline Mock mode
- **WHEN** the application runs with Mock mode enabled via the Settings workspace
- **THEN** all 7 workspaces operate with realistic mock data, chat replies simulate streaming delays, PTY terminal echoes mock device shells with live defusal on high-risk commands, and approval flows update mock state without requiring backend network services

#### Scenario: Operating in Live mode with real backend services
- **WHEN** user enables Live mode and backend health check succeeds at `/api/v1/health`
- **THEN** device and rule stores fetch paginated payloads from `/api/v1/devices` and `/api/v1/rules`, extracting `items` into reactive collections without type errors

#### Scenario: Submitting approval decisions in Live mode
- **WHEN** user approves or rejects an approval ticket in Live mode
- **THEN** the client sends a `POST` request to `/api/v1/approvals/{trace_id}/decision` containing the corresponding decision verdict (`APPROVED` or `REJECTED`) and updates workflow status accordingly

#### Scenario: Reactive store rehydration on mode toggle
- **WHEN** operator toggles the runtime engine mode in Settings from Mock to Live
- **THEN** `modeStore` invalidates existing in-memory data, triggers parallel `fetch` operations on `deviceStore`, `workflowStore`, `ruleStore`, and `auditStore`, and notifies operator via toast notification

#### Scenario: Truthful representation of empty collections in Live mode
- **WHEN** backend endpoints return an empty collection (`items: []`) in Live mode
- **THEN** the API client resolves the empty array directly and the views render a truthful empty state without falling back to mock fixtures

### Requirement: Modular Extensible Dashboard
The system SHALL provide a modular dashboard workspace (`DashboardView`) presenting system health telemetry, active agent status, device inventory counts, pending security approvals, and real-time command execution throughput. The dashboard SHALL support modular widget placement and provide an extensible slot architecture allowing custom widgets to be declared and rendered.

#### Scenario: Viewing default telemetry widgets
- **WHEN** user navigates to the Dashboard workspace
- **THEN** the dashboard renders modular cards for Dual-Agent status, connected devices, pending gate approvals, and command execution rate with animated sparklines and stat pills

### Requirement: Agent Monitoring and Human Approval View
The system SHALL provide an Agent Monitoring workspace (`AgentMonitorView`) incorporating three interconnected sections: Workflow Process View (visualizing Temporal Saga execution timelines), Warning & Alert View (displaying real-time security blocks and threshold alerts), and Manual Modification / Approval Review View (supporting parameter inspection, manual overrides, and approval signals).

#### Scenario: Reviewing and approving suspended workflow
- **WHEN** a workflow halts at an approval gate and user opens the Manual Modification & Approval section
- **THEN** the system displays the proposed command script, diff against baseline configuration, and provides inputs for parameter overrides prior to submitting the approval signal

### Requirement: Device Connection Configuration and Health Probing
The system SHALL provide a Connection Configuration workspace (`ConnectionConfigView`) allowing operators to register new device connection profiles (SSH/NETCONF credentials, port, platform type), view connected devices fetched reactively on component mount, and execute instant connection probes against backend endpoints in Live mode or local simulators in Mock mode.

#### Scenario: Testing device connectivity
- **WHEN** user clicks "Test Connection" on any registered device card or table row
- **THEN** the system issues a `POST` request to `/api/v1/devices/{id}/test-connection` in Live mode (or simulates network probe in Mock mode) and displays actual latency, handshake verification status, and authentication verdict

#### Scenario: Creating device asset in Live mode
- **WHEN** user submits a new device form in Live mode
- **THEN** the system dispatches a `POST` request to `/api/v1/devices`, persists the asset in PostgreSQL, and reloads the device table

### Requirement: Agent Permission and Device Authorization Matrix
The system SHALL provide an Agent Permissions workspace (`AgentPermissionsView`) displaying Agent identity definitions (Network Agent, Host Agent), connected devices, and a granular Agent-to-Device permission matrix dictating which agent may execute read, write, or high-risk commands on each asset.

#### Scenario: Inspecting agent device privilege
- **WHEN** user selects an Agent in the permissions view
- **THEN** the authorization matrix highlights authorized target devices and displays permitted privilege levels (`P0_CRITICAL` through `P3_LOW`)

### Requirement: Logs and Reports Repository with Tag Search
The system SHALL provide a unified Logs and Reports Repository workspace (`LogsReportsView`) containing Log Repository (device-specific CLI interaction logs sourced from `/api/v1/audit-logs` in Live mode), Report Repository (inspection and change completion reports), and Inspector Check Logs (compliance rule audit logs), all searchable by arbitrary metadata tags.

#### Scenario: Searching records by tag
- **WHEN** user enters a tag such as `#bgp-change` or `#device-sw-core-01` into the search bar
- **THEN** the view instantly filters across logs, generated reports, and inspector records matching the selected tag

#### Scenario: Live mode audit log synchronization in repository view
- **WHEN** user opens the Logs and Reports Repository in Live mode
- **THEN** the Log Repository section populates with real audit log records fetched from `auditStore` displaying actual executed commands, operators, and defense judgment actions (`ALLOW` or `BLOCK`)

### Requirement: Centralized Settings Management
The system SHALL provide a comprehensive Settings workspace (`SettingsView`) structured into System Settings (skin selection, Mock/Live mode toggle, language preference), AI Settings (LLM API endpoint, API key, model selection, skill switches, MCP servers), Agent Strategy Settings (collaboration mode, reflection depth, risk approval thresholds), and Other Settings (monitoring probe interval, log retention).

#### Scenario: Configuring LLM API and skills in Settings
- **WHEN** user updates the LLM API endpoint, model name, and toggles custom skills in the AI Settings tab
- **THEN** the settings store persists the configuration and updates agent invocation payloads without requiring page reload
