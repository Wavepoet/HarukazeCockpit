# Spec Delta

## MODIFIED Requirements

### Requirement: Centralized Settings Management
The system SHALL provide a comprehensive Settings workspace (`SettingsView`) structured into System Settings (skin selection, language preference), AI Settings (LLM API endpoint, API key, model selection, skill switches, MCP servers), Agent Strategy Settings (Agent architecture mode selection between Single Agent and Dual Agent, collaboration mode, reflection depth, risk approval thresholds), Other Settings (monitoring probe interval, log retention), and an About Section at the bottom, without any mock runtime toggles. The Skills Registry and MCP Servers sections in AI Settings SHALL adopt compact responsive layouts with vertical scroll constraints (`max-h-80` and `max-h-60`) to accommodate extensive configurations without overrunning screen height. The Skills Registry SHALL provide instant search filtering, active count badges, and an interactive drag-and-drop / click-to-upload dropzone supporting Markdown (`.md`) skill files. When a user drags or uploads a file:
1. If the file is not a Markdown file (`.md`), the system SHALL reject the upload and display an error toast.
2. If the file is a Markdown file but lacks valid skill metadata (name or description in frontmatter/content), the system SHALL reject the upload and display a format error toast.
3. If the file is valid, the system SHALL parse the skill metadata, persist it to the reactive settings store (`localStorage`), automatically enable it, and display a success notification.
At the bottom of `SettingsView`, the system SHALL render a dedicated About card displaying the official project logo, name `hzrukazeCockpit (智能运维驾驶舱与多 Agent 协同编排平台)`, version `1.12.0`, core architecture summary, and copyright.

#### Scenario: Switching Agent Architecture Mode
- **WHEN** user selects Single Agent mode or Dual Agent mode in the Settings workspace
- **THEN** `settingsStore.agentMode` updates reactively and persists to `localStorage`, and the sidebar, dashboard, and cockpit dynamically re-render their labels and telemetry cards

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
- **THEN** the system displays the About card featuring the brand logo, name, version `1.12.0`, and architecture highlights in pure monochrome with crimson accents.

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
