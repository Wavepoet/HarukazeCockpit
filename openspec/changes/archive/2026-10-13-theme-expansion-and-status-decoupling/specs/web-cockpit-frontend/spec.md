# Spec Delta

## MODIFIED Requirements

### Requirement: Centralized Settings Management
The system SHALL provide a comprehensive Settings workspace (`SettingsView`) structured into System Settings (skin selection, language preference), AI Settings (LLM API endpoint, API key, model selection, skill switches, MCP servers), Agent Strategy Settings (Agent architecture mode selection between Single Agent and Dual Agent, collaboration mode, reflection depth, risk approval thresholds), Other Settings (monitoring probe interval, log retention), and an About Section, without any mock runtime toggles. In System Settings, skin selection SHALL provide 7 distinct visual themes: 暖色仪表盘 (`warm`), 暖色暗色 (`warm-dark`), hzrukaze 极简风 (`hzrukaze`), hzrukaze 暗色 (`hzrukaze-dark`), 亮色纯白黑 (`pure-light`), 暗色纯黑白 (`pure-dark`), and 蓝白粉 (`blue-pink`). The system SHALL support backward-compatible alias resolution mapping legacy theme identifiers (`notion` -> `hzrukaze`, `notion-dark` -> `hzrukaze-dark`) in storage persistence and CSS data-theme attributes. The Skills Registry and MCP Servers sections in AI Settings SHALL adopt compact responsive layouts with vertical scroll constraints (`max-h-80` and `max-h-60`) to accommodate extensive configurations without overrunning screen height. The Skills Registry SHALL provide instant search filtering, active count badges, and an interactive drag-and-drop / click-to-upload dropzone supporting Markdown (`.md`) skill files. When a user drags or uploads a file:
1. If the file is not a Markdown file (`.md`), the system SHALL reject the upload and display an error toast.
2. If the file is a Markdown file but lacks valid skill metadata (name or description in frontmatter/content), the system SHALL reject the upload and display a format error toast.
3. If the file is valid, the system SHALL parse the skill metadata, persist it to the reactive settings store (`localStorage`), automatically enable it, and display a success notification.
At the bottom of `SettingsView`, the system SHALL render a dedicated About card displaying the official project logo, name `hzrukazeCockpit (智能运维驾驶舱与多 Agent 协同编排平台)`, version `1.12.0`, core architecture summary, and copyright.

#### Scenario: Switching Agent Architecture Mode
- **WHEN** user selects Single Agent mode or Dual Agent mode in the Settings workspace
- **THEN** `settingsStore.agentMode` updates reactively and persists to `localStorage`, and the sidebar, dashboard, and cockpit dynamically re-render their labels and telemetry cards

#### Scenario: Switching between seven visual themes
- **WHEN** an operator selects any of the 7 themes (`warm`, `warm-dark`, `hzrukaze`, `hzrukaze-dark`, `pure-light`, `pure-dark`, `blue-pink`) in the Settings workspace
- **THEN** the system immediately updates `themeStore.currentTheme`, sets `document.documentElement[data-theme]` to the selected theme ID, persists the preference to `localStorage`, and updates the theme label in the sidebar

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

#### Scenario: Viewing About section
- **WHEN** an operator navigates to the bottom of the Settings workspace
- **THEN** the system displays the About card featuring the brand logo, name, version `1.12.0`, and architecture highlights.

## ADDED Requirements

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
