# Spec Delta

## MODIFIED Requirements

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
At the bottom of `SettingsView`, the system SHALL render a dedicated About card displaying the official project logo, name `HarukazeCockpit (智能运维驾驶舱与多 Agent 协同编排平台)`, version `1.13.2`, core architecture summary, and copyright.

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
- **THEN** the system displays the About card featuring the brand logo, name, version `1.13.2`, and architecture highlights.

#### Scenario: Switching among ten supported system languages
- **WHEN** an operator selects any of the 10 supported languages (`zh-CN`, `en-US`, `es-ES`, `pt-PT`, `ru-RU`, `ja-JP`, `ko-KR`, `hi-IN`, `de-DE`, `fr-FR`) from the Language Settings dropdown
- **THEN** `settingsStore.language` updates immediately, persists to `localStorage` (`hz_language`), displays a localized toast confirmation in the chosen language, and all UI views (including navigation, headers, tables, dialogs, and monitors) dynamically update their text without requiring a full page refresh
