# Spec Delta: web-cockpit-frontend

## MODIFIED Requirements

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

### Requirement: Dual-Mode Transport Engine (Live and Mock)
The system SHALL provide a global transport layer supporting both Live mode (connected to FastAPI REST endpoints, SSE streams, and WebSocket gateways) and Mock mode (in-memory mock generator with simulated delays, typing wave streams, and local echo terminal). Operators SHALL toggle modes exclusively within the Settings workspace under System Settings or have Mock mode automatically activate when backend health probes fail.

#### Scenario: Operating in offline Mock mode
- **WHEN** the application runs with Mock mode enabled via the Settings workspace
- **THEN** all 7 workspaces operate with realistic mock data, chat replies simulate streaming delays, PTY terminal echoes mock device shells with live defusal on high-risk commands, and approval flows update mock state without requiring backend network services

## ADDED Requirements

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
The system SHALL provide a Connection Configuration workspace (`ConnectionConfigView`) allowing operators to register new device connection profiles (SSH/NETCONF credentials, port, platform type), manage connected devices, and execute instant connection probes.

#### Scenario: Testing device connectivity
- **WHEN** user clicks "Test Connection" on any registered device card or table row
- **THEN** the system performs an asynchronous handshake test and displays latency, authentication verdict, and prompt response status

### Requirement: Agent Permission and Device Authorization Matrix
The system SHALL provide an Agent Permissions workspace (`AgentPermissionsView`) displaying Agent identity definitions (Network Agent, Host Agent), connected devices, and a granular Agent-to-Device permission matrix dictating which agent may execute read, write, or high-risk commands on each asset.

#### Scenario: Inspecting agent device privilege
- **WHEN** user selects an Agent in the permissions view
- **THEN** the authorization matrix highlights authorized target devices and displays permitted privilege levels (`P0_CRITICAL` through `P3_LOW`)

### Requirement: Logs and Reports Repository with Tag Search
The system SHALL provide a unified Logs and Reports Repository workspace (`LogsReportsView`) containing Log Repository (device-specific CLI interaction logs), Report Repository (inspection and change completion reports), and Inspector Check Logs (compliance rule audit logs), all searchable by arbitrary metadata tags.

#### Scenario: Searching records by tag
- **WHEN** user enters a tag such as `#bgp-change` or `#device-sw-core-01` into the search bar
- **THEN** the view instantly filters across logs, generated reports, and inspector records matching the selected tag

### Requirement: Centralized Settings Management
The system SHALL provide a comprehensive Settings workspace (`SettingsView`) structured into System Settings (skin selection, Mock/Live mode toggle, language preference), AI Settings (LLM API endpoint, API key, model selection, skill switches, MCP servers), Agent Strategy Settings (collaboration mode, reflection depth, risk approval thresholds), and Other Settings (monitoring probe interval, log retention).

#### Scenario: Configuring LLM API and skills in Settings
- **WHEN** user updates the LLM API endpoint, model name, and toggles custom skills in the AI Settings tab
- **THEN** the settings store persists the configuration and updates agent invocation payloads without requiring page reload
