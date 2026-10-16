# Spec Delta

## MODIFIED Requirements

### Requirement: Centralized Settings Management
The system SHALL provide a comprehensive Settings workspace (`SettingsView`) structured into System Settings (skin selection, language preference), AI Settings (LLM API endpoint, API key, model selection, skill switches, MCP servers), Agent Strategy Settings (Agent architecture mode selection between Single Agent and Dual Agent, collaboration mode, reflection depth, risk approval thresholds), Other Settings (monitoring probe interval, log retention), and an About Section, without any mock runtime toggles. In System Settings, skin selection SHALL provide 8 distinct visual themes: 暖色仪表盘 (`warm`), 暖色暗色 (`warm-dark`), hzrukaze 极简风 (`hzrukaze`), hzrukaze 暗色 (`hzrukaze-dark`), 亮色纯白黑 (`pure-light`), 暗色纯黑白 (`pure-dark`), 蓝白粉 (`blue-pink`), and 夜航玻璃拟态 (`glassmorphism`). The system SHALL support backward-compatible alias resolution mapping legacy theme identifiers (`notion` -> `hzrukaze`, `notion-dark` -> `hzrukaze-dark`) in storage persistence and CSS data-theme attributes. For `glassmorphism`, the theme SHALL render a deep ink night stage (`#0B1322`), uncolored semi-transparent glass cards (`bg-white/5` ~ `bg-white/12`), `backdrop-blur-[60px]`, `backdrop-saturate-[180%]`, a single champagne gold (`#E4B863`) accent, and an atmospheric SVG grain noise overlay without altering existing UI layout or component positions. The Skills Registry and MCP Servers sections in AI Settings SHALL adopt compact responsive layouts with vertical scroll constraints (`max-h-80` and `max-h-60`) to accommodate extensive configurations without overrunning screen height. The Skills Registry SHALL provide instant search filtering, active count badges, and an interactive drag-and-drop / click-to-upload dropzone supporting Markdown (`.md`) skill files. When a user drags or uploads a file:
1. If the file is not a Markdown file (`.md`), the system SHALL reject the upload and display an error toast.
2. If the file is a Markdown file but lacks valid skill metadata (name or description in frontmatter/content), the system SHALL reject the upload and display a format error toast.
3. If the file is valid, the system SHALL parse the skill metadata, persist it to the reactive settings store (`localStorage`), automatically enable it, and display a success notification.
At the bottom of `SettingsView`, the system SHALL render a dedicated About card displaying the official project logo, name `hzrukazeCockpit (智能运维驾驶舱与多 Agent 协同编排平台)`, version `1.12.0`, core architecture summary, and copyright.

#### Scenario: Switching Agent Architecture Mode
- **WHEN** user selects Single Agent mode or Dual Agent mode in the Settings workspace
- **THEN** `settingsStore.agentMode` updates reactively and persists to `localStorage`, and the sidebar, dashboard, and cockpit dynamically re-render their labels and telemetry cards

#### Scenario: Switching between seven visual themes
- **WHEN** an operator selects any of the available visual themes (including `warm`, `warm-dark`, `hzrukaze`, `hzrukaze-dark`, `pure-light`, `pure-dark`, `blue-pink`, or `glassmorphism`) in the Settings workspace
- **THEN** the system immediately updates `themeStore.currentTheme`, sets `document.documentElement[data-theme]` to the selected theme ID, persists the preference to `localStorage`, and updates the theme label in the sidebar

#### Scenario: Selecting Nocturne Glassmorphism theme
- **WHEN** an operator selects the `glassmorphism` theme in the Settings workspace
- **THEN** `document.documentElement` receives `data-theme="glassmorphism"`, rendering deep ink night background `#0B1322` with light wells, white semi-transparent glass surfaces with `backdrop-blur`, directional shadows, champagne gold highlights, and SVG grain texture while retaining all layout coordinates and component positions identical to other themes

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
