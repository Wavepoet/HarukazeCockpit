# web-cockpit-frontend Specification

## Purpose
Provides a production-grade Web Cockpit frontend interface for SRE and network engineers, delivering dual-skin visual themes, interactive agent collaboration, long-running workflow approvals, asset health inspection, full-duplex interactive terminal with live command defusal, security rule simulation, and seamless Mock/Live dual-mode operation.

## Requirements

### Requirement: Cockpit Shell Layout and Rail Navigation
The system SHALL provide a persistent responsive desktop shell consisting of a collapsible left sidebar rail and a main workspace stage. The sidebar SHALL include the brand logo at the top connecting directly to the navigation list without mock or static role profiles, a spring-animated navigation slider pill (`nav-slider-pill`) tracking the active view across 7 primary workspaces defined in `web前端页面.dio` (Dashboard, Agent Cockpit, Agent Monitor, Connection Config, Agent Permissions, Logs & Reports, Settings), an inline pending approval badge counter, engine health status indicators, and the authenticated operator profile card (`authStore.user`) with session sign-out at the bottom. Navigation buttons (`.nav-tab-btn`) SHALL NOT carry independent theme borders or backgrounds, ensuring that active selection is indicated solely by the spring-animated slider pill without duplicate borders or misalignment. The sidebar SHALL dynamically display the agent runtime state reflecting the configured `agentMode` from `settingsStore` (`ONLINE 单核全栈` in Single Agent mode, `ONLINE 双核协同` in Dual Agent mode). The sidebar and main stage SHALL NOT place theme or runtime mode switchers directly on the sidebar footer or home stage, delegating all configurations to the Settings workspace. The sidebar SHALL automatically collapse to an icon rail on viewports 1024px or narrower while supporting manual toggle override with floating tooltip descriptions.

#### Scenario: Navigating between workspaces
- **WHEN** user clicks on any of the 7 navigation tab buttons in the sidebar
- **THEN** the spring slider pill smoothly slides to the target tab position with a 260ms spring cubic-bezier curve, the corresponding workspace panel activates, and the previous workspace unmounts or hides without page reload

#### Scenario: Responsive viewport collapse
- **WHEN** the browser viewport width decreases to 1024px or below without explicit manual toggle
- **THEN** the sidebar collapses into a 76px compact rail, hiding text labels and displaying floating tooltips on hover

#### Scenario: Displaying dynamic agent status in sidebar
- **WHEN** user views the sidebar under Single Agent mode or Dual Agent mode
- **THEN** the sidebar displays the corresponding status label matching `settingsStore.agentMode` without hardcoding "双 Agent"

#### Scenario: Navigation indicator alignment across themes
- **WHEN** user hovers over or selects a navigation tab in the sidebar under any theme (including Nocturne Glassmorphism)
- **THEN** the active tab displays a single, precisely aligned indicator pill without double-bordered frames or position detachment

### Requirement: Dual Skin System with Shared Layout
The system SHALL support dynamic zero-reload skin switching between Warm Dashboard (`warm`, default) and Notion Minimalist (`notion`) via CSS variable tokens injected on the root element, configurable exclusively within the Settings workspace. Both skins SHALL strictly share the identical structural layout, large card radius (`--radius-2xl`), floating input dock, and frosted sidebar styling from `WebUI_demo/2`, changing only background palettes, card surfaces, borders, font alignments, and semantic accent colors without altering spatial geometry.

#### Scenario: Switching from Warm to Notion skin
- **WHEN** user selects the Notion Minimalist skin inside the Settings workspace under System Settings
- **THEN** the system updates the root container `data-theme` attribute to `notion`, switching the background to `#f7f6f3`, card backgrounds to clean white, borders to subtle gray `#e5e7eb`, and primary accent to signature crimson `#eb5757`, while strictly preserving the WebUI-2 centered floating card layout and large border radii

#### Scenario: Persisting skin preference
- **WHEN** user selects a skin theme in Settings and refreshes the browser
- **THEN** the system reads the persisted preference from local storage and restores the chosen skin immediately during initialization

### Requirement: Agent Collaborative Cockpit and Gate Morphing
The system SHALL provide an AI SRE Cockpit workspace featuring a natural language intent input dock, dynamic agent message feeds supporting both Single Agent mode (unified full-stack SRE persona) and Dual Agent mode (distinguishing Network Agent and Host Agent), code preview blocks with SHA-256 digests, typing indicator waves, dynamic tool execution progress items with expandable command stdout details, persistent change ticket proposal cards linked to real Temporal `ChangeRun` workflows, and inline production security gate cards. The workspace SHALL include a collapsible left Session History Drawer allowing operators to switch between multiple persisted conversation threads (categorized by Today, Yesterday, and Earlier), initiate new sessions via a "+ New Chat" action, view message counters, and perform inline session renaming and deletion. The cockpit client SHALL stream tokens, tool calls, tool results, and tickets in real time from the backend `POST /api/v1/agent/chat` SSE endpoint while automatically associating requests with the active `session_id`. When loading an existing session, the system SHALL restore historical messages, executed tool steps, and ticket states without synthetic mock fixtures. The system SHALL render agent narrative text using a GitHub Flavored Markdown (GFM) pipeline with HTML sanitization, supporting structured responsive tables with horizontal scrolling, unordered/ordered lists, blockquotes, headings, and inline code, styled consistent with the active skin palette. When a gate card or change ticket is presented, the system SHALL support one-click Approve or Reject actions, dynamically morphing the card into a confirmed success or blocked alert state and synchronizing the pending count in the sidebar. When no conversation messages exist in the current session, the workspace SHALL render an idle readiness state featuring the official hzrukaze brand geometric logo and active agent mode guidance without synthetic pre-filled conversation history.

#### Scenario: Displaying idle state in Live mode
- **WHEN** user enters the Agent Cockpit workspace with no prior messages
- **THEN** the workspace renders the official hzrukaze geometric cube brand logo, displays neutral "AI 运维交互座舱就绪" guidance, matching the active agent mode without hardcoding "双 Agent"

#### Scenario: Streaming live LLM response
- **WHEN** user dispatches a message in the Cockpit dock
- **THEN** the client subscribes to the backend `/api/v1/agent/chat` SSE stream and renders tokens progressively with typing wave indicators until completion

#### Scenario: Rendering interactive tool execution feedback
- **WHEN** the stream emits a `tool_call` event during Agent reasoning
- **THEN** the message feed displays a collapsible tool progress banner indicating the active tool name, target device, and executed command, expanding to display stdout output when the corresponding `tool_result` event arrives

#### Scenario: Rendering real change ticket card
- **WHEN** the stream emits a `ticket` event containing a newly generated `trace_id`
- **THEN** the message feed renders a dedicated change ticket card with target device, command count, pending approval state, and a link to view the live workflow timeline in the Workflow Monitor

#### Scenario: Rendering structured GFM tables in Agent responses
- **WHEN** an AI response contains Markdown table syntax (`| Header | ... |`)
- **THEN** the system parses and renders a structured HTML table with styled header rows, alternating zebra backgrounds matching `--theme-bg-card-secondary`, subtle borders matching `--theme-border`, and wraps the table in a responsive horizontal-scroll container preventing layout overflow

#### Scenario: Sanitizing rich Markdown content
- **WHEN** an AI response contains raw HTML tags or potentially malicious script injection vectors
- **THEN** the rendering pipeline purifies the HTML output via DOMPurify before mounting into the view DOM, preserving safe formatting while neutralizing script execution risks

#### Scenario: Approving high-risk change gate
- **WHEN** user clicks "Approve and Release" on an inline security gate card
- **THEN** the button enters loading state, the card smoothly morphs into a green verified banner, sends the approval signal to the workflow engine, and decrements the global pending approval badge counter to zero

#### Scenario: Rejecting high-risk change gate
- **WHEN** user clicks "Reject Change" on an inline security gate card
- **THEN** the card morphs into a coral-red rejection banner, triggers audit logging of the rejected event, and cancels subsequent execution steps

#### Scenario: Switching between persistent sessions in drawer
- **WHEN** an operator clicks on an existing session item in the Session History Drawer
- **THEN** the Cockpit workspace switches active session context, clears existing feed, fetches historical messages from `/api/v1/agent/sessions/{session_id}`, and displays past turns with preserved formatting and past gate verdicts.

#### Scenario: Creating a new session from drawer
- **WHEN** an operator clicks the "+ New Chat" button in the Session History Drawer
- **THEN** the system resets the active message feed to the clean readiness state, prepares a new conversational container, and updates the drawer list once the first message is sent.

#### Scenario: Deleting a session from drawer
- **WHEN** an operator confirms deletion of a session in the drawer
- **THEN** the system dispatches `DELETE /api/v1/agent/sessions/{session_id}`, removes the session from the list, and falls back to a new clean conversation if the deleted session was currently active.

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
The system SHALL integrate an interactive terminal powered by `@xterm/xterm` connected to `/ws/v1/devices/{device_id}/terminal`. The terminal SHALL support full-duplex character streaming, debounced window resize frames (`{"type": "resize", "cols": int, "rows": int}`), asciinema session recording indicators, and truthful reactive connection status indicators (`CONNECTING`, `CONNECTED`, `DISCONNECTED`). The UI SHALL present visual disconnection alerts if the connection drops unexpectedly. Upon receiving a blocked command defusal response from the server, the terminal SHALL immediately render a bright-red critical defusal warning banner and echo a remote `SIGINT` interruption.

#### Scenario: Intercepting dangerous command in terminal
- **WHEN** user types a blocked command such as `rm -rf /` or `write erase` and presses Enter in the terminal
- **THEN** the terminal displays a bold red `[hzrukaze Cockpit] CRITICAL DEFUSAL` warning banner, prevents command dispatch on the remote host, and echoes Ctrl+C without terminating the WebSocket session

#### Scenario: Resizing terminal window
- **WHEN** the browser window or terminal container is resized
- **THEN** the terminal fit addon recalculates columns and rows and transmits a JSON resize control frame over the WebSocket connection

#### Scenario: Truthful connection status and disconnect feedback
- **WHEN** the terminal WebSocket closes or encounters an unexpected connection termination
- **THEN** the status badge SHALL promptly transition to `DISCONNECTED` with a warning badge, preventing misleading `CONNECTED` status indicators while disconnected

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
The system SHALL provide a pure Live transport layer connecting directly to FastAPI REST endpoints, SSE streams, and WebSocket gateways, with zero synthetic mock modes, zero in-memory fallback simulators, and zero artificial delays. The API client SHALL strictly dispatch real network requests and return genuine backend responses without substituting mock fixtures, displaying clear empty states when collections are empty. The application SHALL NOT offer any user-facing Mock mode toggles or in-browser simulated terminal loops.

#### Scenario: Operating in offline Mock mode
- **WHEN** user accesses the application
- **THEN** the system operates exclusively via live backend connections and does not activate mock mode simulators, mock timers, or loopback echoes

#### Scenario: Operating in Live mode with real backend services
- **WHEN** user connects to backend services and health check succeeds at `/api/v1/health`
- **THEN** device and rule stores fetch paginated payloads from `/api/v1/devices` and `/api/v1/rules`, extracting `items` into reactive collections without type errors

#### Scenario: Submitting approval decisions in Live mode
- **WHEN** user approves or rejects an approval ticket in Live mode
- **THEN** the client sends a `POST` request to `/api/v1/approvals/{trace_id}/decision` containing the corresponding decision verdict (`APPROVED` or `REJECTED`) and updates workflow status accordingly

#### Scenario: Reactive store rehydration on mode toggle
- **WHEN** user triggers a store refresh or reconnection probe
- **THEN** the application invalidates existing in-memory data, triggers parallel `fetch` operations on `deviceStore`, `workflowStore`, `ruleStore`, and `auditStore`, and queries live backend endpoints

#### Scenario: Truthful representation of empty collections in Live mode
- **WHEN** backend endpoints return an empty collection (`items: []`) in Live mode
- **THEN** the API client resolves the empty array directly and the views render a truthful empty state without falling back to mock fixtures

### Requirement: Modular Extensible Dashboard
The system SHALL provide a modular dashboard workspace (`DashboardView`) presenting system health telemetry, active agent status reflecting the configured `agentMode` (1/1 unified agent in Single Agent mode vs 2/2 dual agents in Dual Agent mode), device inventory counts, pending security approvals, and real-time command execution throughput. The dashboard SHALL support modular widget placement and provide an extensible slot architecture allowing custom widgets to be declared and rendered.

In Live mode, the command throughput monitor SHALL compute and display true real-time execution throughput (`ops/s`) across a rolling time-window buffer derived from actual audit records. The chart SHALL feature a clean, minimal vertical (Y-axis) coordinate reference displaying dynamic peak, mid-point, and baseline (`0`) scale values alongside the unit label `ops/s`. To preserve visual clarity and breathing room, the chart SHALL utilize subtle ghost-ticks and a single muted baseline rather than prominent full-width cross-chart dashed grid lines. The monitor SHALL run a real-time interval ticker that smoothly shifts rolling time buckets and decays throughput to zero when no new commands are processed, rendering an idle state ("待命就绪 0 ops/s") when no commands have been dispatched. Each bar SHALL support interactive hover states displaying exact throughput and average latency. Custom widgets SHALL only display operator-configured cards without synthetic defaults.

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

#### Scenario: Real-time throughput rolling window and minimal Y-axis scale
- **WHEN** commands are dispatched and executed across managed devices
- **THEN** the throughput chart dynamically scales its vertical Y-axis peak and mid-point values, plots real-time `ops/s` bars against a muted baseline without disruptive full-width dashed grid lines, and shifts rolling time buckets leftward at periodic tick intervals

#### Scenario: Hovering throughput bar for detail inspection
- **WHEN** an operator hovers over an active throughput bar
- **THEN** the system displays a lightweight tooltip overlay containing the exact throughput rate (`X ops/s`) and average command latency (`Y ms`) for that time bucket

### Requirement: Agent Monitoring and Human Approval View
The system SHALL provide an Agent Monitoring workspace (`AgentMonitorView`) incorporating three interconnected sections: Workflow Process View (visualizing Temporal Saga execution timelines), Warning & Alert View (displaying real-time security blocks and threshold alerts), and Manual Modification / Approval Review View (supporting parameter inspection, manual overrides, and approval signals).

#### Scenario: Reviewing and approving suspended workflow
- **WHEN** a workflow halts at an approval gate and user opens the Manual Modification & Approval section
- **THEN** the system displays the proposed command script, diff against baseline configuration, and provides inputs for parameter overrides prior to submitting the approval signal

### Requirement: Device Connection Configuration and Health Probing
The system SHALL provide a Connection Configuration workspace (`ConnectionConfigView`) allowing operators to register new device connection profiles across multiple protocols (`SSH`, `NETCONF`, `RESTCONF`, `Vendor REST API`, `Telnet`, `SNMP`), view the Connected Devices Table (`连接设备表 (Connected Devices Table)`) fetched reactively on component mount, edit existing device configurations, execute instant connection probes directly against backend endpoints, and manage system-wide tags via a Global Tag Pool Manager. In the device creation and editing modal:
1. The modal SHALL provide a protocol selector; selecting a protocol SHALL automatically synchronize the management port to the protocol's default port (`SSH: 22`, `NETCONF: 830`, `RESTCONF: 443`, `Vendor REST: 443`, `Telnet: 23`, `SNMP: 161`) unless a non-default custom port has been explicitly entered by the operator.
2. In creation mode, device address (`ip`), username (`username`), and password fields SHALL be initialized as empty strings (`""`), displaying distinct grey placeholder guidance (`placeholder-[var(--theme-text-muted)]`) rather than pre-populating dummy text that requires manual deletion.
3. Password and secret input fields SHALL provide an interactive eye toggle icon (`Show / Hide Password`) enabling operators to switch between masked ciphertext (`type="password"`) and visible plaintext (`type="text"`).
4. In editing mode, password input fields SHALL remain blank by default with a placeholder indicating that leaving the field empty retains the existing password. The frontend SHALL NOT transmit a `credentials` payload in `PATCH` requests unless the operator has actively entered a new password, private key, or authentication secret, thereby preventing accidental wiping of stored credentials.
5. The modal SHALL dynamically render a protocol-tailored parameter card exposing only relevant credential and transport parameters (SSH password/key and enable privilege secret; NETCONF transport and datastore; RESTCONF token/basic credentials and self-signed certificate toggle; Vendor REST preset; Telnet plaintext warning and character set; SNMP community and version).
6. In the Connected Devices Table, the system SHALL render distinct glowing protocol badges (`SSH:22`, `NETCONF:830`, `RESTCONF:443`, `TELNET:23`, etc.) and SHALL conditionally display the "Open Terminal" button only for interactive CLI stream protocols (`SSH`, `Telnet`), disabling or replacing the button with an RPC/API probe trigger for non-CLI protocols.
7. Tag selection SHALL provide a dynamic filterable dropdown showing existing system tags with typing filter and Enter key creation, without static hardcoded preset tags.
8. Upon completing a single or bulk connection probe, the system SHALL immediately update the target device's reactive `status` in `deviceStore` to match the probe verdict (`online` or `offline`), preventing state desynchronization upon page refresh.
9. Global Tag Pool Management:
   - Adjacent to the tag filter capsules, the system SHALL provide a dedicated "Tag Management" (`标签管理`) action button.
   - Clicking the button SHALL open a centered Global Tag Pool modal displaying all registered tags, their associated device count, and the list of bound devices.
   - The modal SHALL allow operators to:
     - Add new standalone tags to the global pool;
     - Rename an existing tag inline, which SHALL atomically update `dev.tags` across all bound devices and persist the changes via backend device update endpoints;
     - Delete an existing tag, which SHALL remove the tag from the global pool and unbind it from all associated devices with backend persistence.

#### Scenario: Opening create device modal displays clean empty inputs with placeholder guidance
- **WHEN** user clicks "+ 新建设备" to open the device registration modal
- **THEN** the IP address, username, and password fields are empty (`""`) and display subtle grey placeholder text, allowing immediate typing without requiring manual backspace deletion

#### Scenario: Toggling password visibility in device modal
- **WHEN** user clicks the eye toggle icon adjacent to a password input field
- **THEN** the input type dynamically alternates between `password` and `text`, updating the icon state and allowing plaintext verification of typed secrets

#### Scenario: Editing an existing device configuration
- **WHEN** user clicks "Edit" on a device row in the connected devices table
- **THEN** the system displays an edit modal pre-filled with the device's existing name, IP, port, category, collector template, and tags, leaving the password input blank with placeholder guidance, and submitting a `PATCH` request that omits credentials when passwords are not modified

#### Scenario: Editing device with a new password
- **WHEN** user opens the edit modal, enters a newly changed password into the password field, and clicks Save
- **THEN** the frontend includes the updated password in `payload.credentials`, allowing the backend to merge and update the secret

#### Scenario: Testing device connectivity
- **WHEN** user clicks "Test Connection" on any registered device card or table row
- **THEN** the system issues a `POST` request to `/api/v1/devices/{id}/test-connection`, updates the target device's reactive status in `deviceStore` immediately, and displays actual latency, handshake verification status, and authentication verdict

#### Scenario: Creating device asset in Live mode
- **WHEN** user submits a new device form in Live mode
- **THEN** the system dispatches a `POST` request to `/api/v1/devices`, persists the asset in PostgreSQL, and reloads the device table

#### Scenario: Selecting and filtering tags in device form
- **WHEN** user focuses on or clicks the tag input field in the device modal
- **THEN** the system displays a dropdown list of available existing tags filtered dynamically by the user's keystrokes, and adds the selected or newly entered tag upon click or Enter keypress

#### Scenario: Retaining probed offline status after page refresh
- **WHEN** user tests connection on an unreachable device and subsequently refreshes the browser page
- **THEN** the connected devices table retains and displays the device's status as offline based on persisted database state rather than reverting to online

#### Scenario: Switching protocol dynamically updates default port and parameters
- **WHEN** an operator selects `RESTCONF` in the device creation modal
- **THEN** the form SHALL automatically set the port to 443, hide the SSH private key and enable password fields, and display the RESTCONF token input, base path, and self-signed certificate toggle.

#### Scenario: Displaying protocol badge and conditional terminal action
- **WHEN** the Connected Devices Table lists a RESTCONF or SNMP device
- **THEN** the row SHALL render a distinct protocol badge and the action column SHALL not provide an active interactive Web-PTY terminal launch button.

#### Scenario: Opening global tag pool manager
- **WHEN** an operator clicks the "Tag Management" button in `ConnectionConfigView`
- **THEN** the system displays the centered Global Tag Pool modal listing all registered tags with their bound device counts and names

#### Scenario: Renaming a tag in the global tag pool
- **WHEN** an operator renames tag `prod` to `production` and confirms
- **THEN** the system iterates through all devices bearing tag `prod`, updates their tags list to replace `prod` with `production`, saves each updated device, and refreshes the tag filter capsules and table

#### Scenario: Deleting a tag from the global tag pool
- **WHEN** an operator deletes tag `deprecated` in the tag manager modal and confirms the dialog
- **THEN** the system removes `deprecated` from all associated devices, persists the changes, and cleans the tag from the global pool and filter capsules

### Requirement: Agent Permission and Device Authorization Matrix
The system SHALL provide an Agent Permissions and Execution Governance workspace (`AgentPermissionsView`) incorporating:
1. Agent identity definitions (Network Agent, Host Agent) and operational scopes;
2. An interactive Rule Group Selector module that displays the currently selected rule group, and upon click expands a menu of available built-in groups (the 8 fine-grained domain groups plus aggregate baselines) and user-created custom rule groups with active rule counts and delete actions, terminating with a `+ 创建安全规则组` (Create Rule Group) navigation trigger;
3. A focused Rule Group Inspector displaying the selected group's metadata, deletion controls (for custom groups), and rule list with live toggles;
4. A dedicated Create Rule Group view accessible via the bottom selector action, supporting group name, ID, platform category, description, and multi-select rule association, with back navigation to the group inspector;
5. A Device Rule Governance table displaying all managed devices, enabling operators to assign one or more rule groups to devices via multi-select tags, and configure device-specific extra rules.

#### Scenario: Inspecting agent device privilege
- **WHEN** an operator accesses the Agent Permissions workspace
- **THEN** the interface displays Agent identity definitions, the Rule Group Selector module defaulting to the first rule group, and the Device Rule Governance table.

#### Scenario: Switching active rule group via selector dropdown
- **WHEN** an operator clicks the Rule Group Selector module and selects a different rule group from the dropdown list
- **THEN** the view updates to focus on the selected rule group and renders its specific assigned rules and metadata.

#### Scenario: Navigating to create rule group view
- **WHEN** an operator opens the Rule Group Selector module and clicks the `+ 创建安全规则组` item at the bottom of the list
- **THEN** the workspace transitions to the dedicated Create Rule Group view with form fields for group details and a multi-select rule checklist, along with a back navigation button.

#### Scenario: Deleting a custom rule group from UI
- **WHEN** an operator triggers deletion on a custom rule group and confirms the prompt
- **THEN** the system calls `DELETE /api/v1/rules/groups/{id}`, removes the group from the list, switches focus to a default group, and refreshes device assignments.

#### Scenario: Assigning rule groups to a device
- **WHEN** an operator selects or deselects rule groups for a device in the Device Rule Governance table
- **THEN** the system updates the device's assigned rule groups and persists the configuration to the backend database.

#### Scenario: Adding device-specific extra rules
- **WHEN** an operator configures an extra rule on a specific device and saves changes
- **THEN** the system persists the private rule in the device's metadata, ensuring it takes precedence over inherited rule groups during command evaluation on that device.

### Requirement: Logs and Reports Repository with Tag Search
The system SHALL provide a unified Logs and Reports Repository workspace (`LogsReportsView`) containing Log Repository (device-specific CLI interaction logs sourced from `/api/v1/audit-logs` in Live mode), Report Repository (inspection and change completion reports), and Inspector Check Logs (compliance rule audit logs), all searchable by arbitrary metadata tags.

#### Scenario: Searching records by tag
- **WHEN** user enters a tag such as `#bgp-change` or `#device-sw-core-01` into the search bar
- **THEN** the view instantly filters across logs, generated reports, and inspector records matching the selected tag

#### Scenario: Live mode audit log synchronization in repository view
- **WHEN** user opens the Logs and Reports Repository in Live mode
- **THEN** the Log Repository section populates with real audit log records fetched from `auditStore` displaying actual executed commands, operators, and defense judgment actions (`ALLOW` or `BLOCK`)

### Requirement: Centralized Settings Management
The system SHALL provide a comprehensive Settings workspace (`SettingsView`) structured into System Settings (skin selection, language preference), AI Settings (LLM API endpoint, API key, model selection, skill switches, MCP servers), Agent Strategy Settings (Agent architecture mode selection between Single Agent and Dual Agent, collaboration mode, reflection depth, risk approval thresholds), Other Settings (monitoring probe interval, log retention), and an About Section, without any mock runtime toggles. In System Settings, skin selection SHALL provide 8 distinct visual themes: 暖色仪表盘 (`warm`), 暖色暗色 (`warm-dark`), hzrukaze 极简风 (`hzrukaze`), hzrukaze 暗色 (`hzrukaze-dark`), 亮色纯白黑 (`pure-light`), 暗色纯黑白 (`pure-dark`), 蓝白粉 (`blue-pink`), and 夜航玻璃拟态 (`glassmorphism`). The system SHALL support backward-compatible alias resolution mapping legacy theme identifiers (`notion` -> `hzrukaze`, `notion-dark` -> `hzrukaze-dark`) in storage persistence and CSS data-theme attributes. For `glassmorphism`, the theme SHALL render a deep ink night stage (`#0B1322`), uncolored semi-transparent glass cards (`bg-white/5` ~ `bg-white/12`), scoped and performant backdrop blur (12px ~ 16px), a single champagne gold (`#E4B863`) accent, and an isolated hardware-accelerated fixed canvas background without `background-attachment: fixed` or heavy CPU-blocking SVG turbulence filters. Theme rules SHALL NOT apply forced `!important` button borders or backgrounds to navigation controls (`.nav-tab-btn`, `.settings-tab-btn`, `.sidebar-toggle-btn`), preventing dual-frame misalignment with slider pills. Card transitions SHALL NOT override transform with `!important` to prevent coordinate fight with view-entrance animations (`warmViewEntrance`). In System Settings, the language preference selector SHALL support 10 global system languages: 简体中文 (`zh-CN`), English (`en-US`), Español (`es-ES`), Português (`pt-PT`), Русский (`ru-RU`), 日本語 (`ja-JP`), 한국어 (`ko-KR`), हिन्दी (`hi-IN`), Deutsch (`de-DE`), and Français (`fr-FR`), dynamically rendered with native names and language tags. Switching languages SHALL immediately update reactive state, persist the preference to `localStorage` (`hz_language`), display a localized confirmation toast in the target language, and re-render all localized cockpit views without page reload. The Skills Registry and MCP Servers sections in AI Settings SHALL adopt compact responsive layouts with vertical scroll constraints (`max-h-80` and `max-h-60`) to accommodate extensive configurations without overrunning screen height. The Skills Registry SHALL provide instant search filtering, active count badges, and an interactive drag-and-drop / click-to-upload dropzone supporting Markdown (`.md`) skill files. When a user drags or uploads a file:
1. If the file is not a Markdown file (`.md`), the system SHALL reject the upload and display an error toast.
2. If the file is not a Markdown file but lacks valid skill metadata (name or description in frontmatter/content), the system SHALL reject the upload and display a format error toast.
3. If the file is valid, the system SHALL parse the skill metadata, persist it to the reactive settings store (`localStorage`), automatically enable it, and display a success notification.
4. Interactive Skill Inspector and Online Markdown Editor:
   - Every skill item card SHALL be clickable. Clicking a skill card SHALL trigger a centered modal with backdrop dimming (`bg-black/60 backdrop-blur-sm`).
   - The modal SHALL display the skill's name, ID, category badge, and active status toggle.
   - The modal SHALL present the skill's full instructions / system prompt in an editable monospaced textarea supporting Markdown content.
   - Operators SHALL be able to modify the skill's title, description, and Markdown instructions online; clicking "Save Changes" SHALL persist the modifications to `settingsStore` and `localStorage` (`hz_skills`).
   - The modal SHALL provide a prominent "Delete Skill" button with confirmation to remove the skill from the registry.
5. Interactive MCP Server Inspector and Deletion:
   - Every MCP server card SHALL be clickable to open a centered MCP Server Inspector modal with backdrop dimming.
   - The modal SHALL display the server name, endpoint URL, connection status, connection test action, and a prominent "Delete MCP Server" button with confirmation.
At the bottom of `SettingsView`, the system SHALL render a dedicated About card displaying the official project logo, name `HarukazeCockpit (智能运维驾驶舱与多 Agent 协同编排平台)`, version `1.0.0`, core architecture summary, and copyright.

#### Scenario: Switching Agent Architecture Mode
- **WHEN** user selects Single Agent mode or Dual Agent mode in the Settings workspace
- **THEN** `settingsStore.agentMode` updates reactively and persists to `localStorage`, and the sidebar, dashboard, and cockpit dynamically re-render their labels and telemetry cards

#### Scenario: Switching between seven visual themes
- **WHEN** an operator selects any of the available visual themes (including `warm`, `warm-dark`, `hzrukaze`, `hzrukaze-dark`, `pure-light`, `pure-dark`, `blue-pink`, or `glassmorphism`) in the Settings workspace
- **THEN** the system immediately updates `themeStore.currentTheme`, sets `document.documentElement[data-theme]` to the selected theme ID, persists the preference to `localStorage`, and updates the theme label in the sidebar

#### Scenario: Selecting Nocturne Glassmorphism theme
- **WHEN** an operator selects the `glassmorphism` theme in the Settings workspace
- **THEN** `document.documentElement` receives `data-theme="glassmorphism"`, rendering deep ink night background `#0B1322` via a hardware-accelerated fixed layer, white semi-transparent glass surfaces with scoped blur, champagne gold highlights, and seamless 60fps scrolling and view transitions without frame misalignments

#### Scenario: Backward-compatible initialization of legacy theme keys
- **WHEN** the frontend application initializes with legacy `localStorage` value `"notion"` or `"notion-dark"`
- **THEN** `themeStore.initTheme()` automatically resolves the legacy keys to `"hzrukaze"` or `"hzrukaze-dark"` respectively, ensuring consistent theme application without fallback resetting to default

#### Scenario: Configuring LLM API and skills in Settings
- **WHEN** user updates the LLM API endpoint, model name, and toggles custom skills in the AI Settings tab
- **THEN** the settings store persists the configuration to `localStorage` (`hz_skills`) and passes updated values to backend chat requests without requiring page reload

#### Scenario: Filtering skills in compact registry view
- **WHEN** user enters a keyword into the Skills search bar in AI Settings
- **THEN** the system filters the skills displayed in the compact dual-column grid in real time while displaying the count of enabled skills versus total skills

#### Scenario: Registering a new MCP endpoint
- **WHEN** user clicks "Add MCP Server" and provides a name and endpoint URL
- **THEN** the system adds the new MCP server item to `settingsStore.mcpServers`, persists it to `localStorage` (`hz_mcp_servers`), and displays it in the compact MCP list

#### Scenario: Dragging and dropping valid skill markdown file
- **WHEN** an operator drags a valid `.md` skill file containing metadata into the Skills Registry dropzone
- **THEN** the system parses the file, adds the new skill item to the list with `enabled = true`, persists it in localStorage, and shows a success toast.

#### Scenario: Dragging non-markdown or invalid file
- **WHEN** an operator drops a non-`.md` file (e.g. `.png`, `.json`, `.exe`) or an empty/malformed markdown file into the dropzone
- **THEN** the system rejects the file without altering existing skills and immediately displays an error toast informing the user of the invalid file format.

#### Scenario: Inspecting and editing skill content in centered modal
- **WHEN** an operator clicks a skill card in the Skills Registry
- **THEN** the background dims with a blur overlay and a centered modal displays the skill details with its full Markdown instructions in an online editor; editing content and clicking Save persists changes to `settingsStore`

#### Scenario: Deleting a skill from the skill inspector modal
- **WHEN** an operator clicks "Delete Skill" in the skill inspector modal and confirms the prompt
- **THEN** the system removes the skill from `settingsStore.skills`, updates `localStorage`, closes the modal, and shows a removal toast

#### Scenario: Inspecting and deleting an MCP server
- **WHEN** an operator clicks an MCP server card in the MCP list and selects "Delete MCP Server" in the resulting modal
- **THEN** the system removes the server from `settingsStore.mcpServers`, updates `localStorage`, and removes the card from the UI

#### Scenario: Viewing About section
- **WHEN** an operator navigates to the bottom of the Settings workspace
- **THEN** the system displays the About card featuring the brand logo, name, version `1.0.0`, and architecture highlights.

#### Scenario: Switching among ten supported system languages
- **WHEN** an operator selects any of the 10 supported languages (`zh-CN`, `en-US`, `es-ES`, `pt-PT`, `ru-RU`, `ja-JP`, `ko-KR`, `hi-IN`, `de-DE`, `fr-FR`) from the Language Settings dropdown
- **THEN** `settingsStore.language` updates immediately, persists to `localStorage` (`hz_language`), displays a localized toast confirmation in the chosen language, and all UI views (including navigation, headers, tables, dialogs, and monitors) dynamically update their text without requiring a full page refresh

### Requirement: Operational Semantic Status Indicators Decoupled from Themes
The system SHALL decouple all operational state and telemetry indications—including managed device connectivity, backend gateway health, WebPTY interactive terminal session state, security rule verdict tags, approval gate resolutions, and compliance inspection results—from visual theme primary palettes.
1. Across all visual themes (including red-primary and monochromatic themes), operational states SHALL strictly adhere to fixed industrial semantic colors:
   - Positive/online/connected/approved/compliant states SHALL strictly render in emerald green (`#10b981`), with matching translucent green badge backgrounds and borders.
   - Warning/negotiating/connecting/suspended-approval states SHALL strictly render in amber (`#f59e0b`), with matching translucent amber badge backgrounds and borders.
   - Negative/offline/disconnected/blocked/violation states SHALL strictly render in rose red (`#ef4444` / `#f43f5e`), with matching translucent red badge backgrounds and borders.
2. The system SHALL define global semantic CSS tokens (`--status-online`, `--status-offline`, `--status-warning`) in `tokens.css` independent of `[data-theme]` attributes.
3. In `DashboardView`, device connection rate SHALL dynamically reflect status health thresholds (≥90% green, 70%-89% amber, <70% red) rather than binding unconditionally to the theme's primary color.

#### Scenario: Online device rendering in red-accented theme
- **WHEN** an operator activates the `hzrukaze` or `hzrukaze-dark` theme and views the Connected Devices Table in `ConnectionConfigView` or `AssetInventoryView`
- **THEN** online devices SHALL render emerald green status dots and emerald green status badges, and SHALL NOT inherit the red primary theme color

#### Scenario: Terminal session connection state display
- **WHEN** a WebPTY terminal session connects to a managed device under any active theme
- **THEN** the status bar in `WebPtyTerminalView` SHALL display an emerald green indicator dot and emerald green `CONNECTED` text, transitioning to amber during `CONNECTING` and rose red when `DISCONNECTED`

#### Scenario: Gateway and backend service status in sidebar
- **WHEN** the FastAPI backend gateway is healthy and online
- **THEN** the indicator badge in `CockpitSidebar` and `SettingsView` SHALL display an emerald green pulsing dot with emerald green status text regardless of the selected skin theme

#### Scenario: Human approval gate resolution rendering
- **WHEN** an operator approves a suspended execution gate in `AgentCockpitView` or `AgentMonitorView`
- **THEN** the approved confirmation card SHALL render an emerald green checkmark and emerald green status badge, while rejected gates render rose red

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

### Requirement: Modular Internationalization Architecture and Locale Fallback
The frontend internationalization system SHALL decouple locale dictionaries into modular standalone files under `src/frontend/src/i18n/locales/` (`zh-CN.ts`, `en-US.ts`, `es-ES.ts`, `pt-PT.ts`, `ru-RU.ts`, `ja-JP.ts`, `ko-KR.ts`, `hi-IN.ts`, `de-DE.ts`, `fr-FR.ts`) and maintain centralized language metadata in `src/frontend/src/i18n/meta.ts`. The `useI18n()` composable SHALL provide a strongly typed `t(key, params?, fallback?)` translation function that enforces hierarchical fallback resolution (`selected_language` -> `zh-CN` -> `fallback` -> `key`) ensuring zero empty strings or UI crashes even if specific localized keys are missing in newer locales.

#### Scenario: Fallback resolution for unlocalized key
- **WHEN** a view calls `t(key)` for a key that exists in `zh-CN` but is not present in the currently selected locale dictionary
- **THEN** `useI18n()` SHALL transparently return the baseline `zh-CN` translation value instead of returning empty or throwing an exception

### Requirement: Fixed Red-Theme Centered Login View
The Web Cockpit SHALL provide a dedicated login view at route `/login` rendered in a fixed deep-red theme independent of any system-wide or user-configured theme preferences.
1. The login view SHALL NOT apply or reflect the active `[data-theme]` setting (including dark, light, or custom accents) to prevent exposing internal theme preferences prior to authentication.
2. The login interface SHALL render all essential inputs strictly centered vertically and horizontally on the viewport.
3. The `HarukazeCockpit.svg` logo and system name SHALL be positioned directly above the username and password input controls.
4. The password input field SHALL provide an interactive toggle to switch between hidden mask and cleartext display.
5. The login view SHALL NOT display any registration links, registration buttons, or self-service account creation flows.

#### Scenario: User navigates to login page
- **WHEN** user visits `/login`
- **THEN** page renders with fixed red theme, displays centered SVG logo and credentials inputs, and contains no registration controls

#### Scenario: Submitting invalid credentials on login view
- **WHEN** user enters invalid credentials and clicks login button
- **THEN** UI displays an error notice indicating invalid username or password without leaving the login view

### Requirement: Global Route Guard and Token Lifecycle Management
The Web Cockpit frontend SHALL enforce route protection using a global router navigation guard.
1. Any navigation targeting a route other than `/login` when no valid authentication token is present in the application state SHALL be redirected to `/login` preserving the intended destination in a query parameter (e.g. `?redirect=...`).
2. When any HTTP request receives an HTTP 401 Unauthorized response, the frontend HTTP client SHALL automatically clear stored session tokens and redirect the user to `/login`.
3. Upon successful login, the frontend SHALL redirect the user to their originally requested path or default to the root dashboard `/`.

#### Scenario: Unauthenticated access redirected
- **WHEN** an unauthenticated visitor navigates directly to `/devices`
- **THEN** router redirects visitor to `/login?redirect=%2Fdevices`

#### Scenario: Automatic logout on token expiry
- **WHEN** user performs an action after token expiration resulting in an HTTP 401 response
- **THEN** frontend clears state and redirects user to `/login`

### Requirement: System Settings Account Management Panel
The Web Cockpit SHALL provide a dedicated "账号管理" (Account Management) tab within `SettingsView`.
1. The account management tab SHALL be visible and accessible only when the logged-in user possesses the `admin` role.
2. The panel SHALL display the list of all registered users with their username, role, active status, creation date, and management actions (reset password, toggle status, delete).
3. The panel SHALL provide an administrative toggle to enable or disable "允许普通用户修改密码" (Allow users to change password).
4. For non-admin users, if self-service password modification is enabled by the administrator, a self-service password change card SHALL be displayed in the user profile/settings view; if disabled, all self-service password change controls SHALL remain hidden.

#### Scenario: Admin views account management in settings
- **WHEN** an authenticated admin opens `SettingsView`
- **THEN** "账号管理" tab is available displaying user management table and the user password change policy toggle

#### Scenario: Operator view with password change disabled
- **WHEN** an authenticated operator opens `SettingsView` while `allow_user_password_change` is false
- **THEN** "账号管理" tab is hidden and self-service password change controls are not displayed
