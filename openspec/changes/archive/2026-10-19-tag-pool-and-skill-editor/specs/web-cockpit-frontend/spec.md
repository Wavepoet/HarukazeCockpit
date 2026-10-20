# Spec Delta

## MODIFIED Requirements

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

### Requirement: Centralized Settings Management
The system SHALL provide a comprehensive Settings workspace (`SettingsView`) structured into System Settings (skin selection, language preference), AI Settings (LLM API endpoint, API key, model selection, skill switches, MCP servers), Agent Strategy Settings (Agent architecture mode selection between Single Agent and Dual Agent, collaboration mode, reflection depth, risk approval thresholds), Other Settings (monitoring probe interval, log retention), and an About Section, without any mock runtime toggles. In System Settings, skin selection SHALL provide 8 distinct visual themes: 暖色仪表盘 (`warm`), 暖色暗色 (`warm-dark`), hzrukaze 极简风 (`hzrukaze`), hzrukaze 暗色 (`hzrukaze-dark`), 亮色纯白黑 (`pure-light`), 暗色纯黑白 (`pure-dark`), 蓝白粉 (`blue-pink`), and 夜航玻璃拟态 (`glassmorphism`). The system SHALL support backward-compatible alias resolution mapping legacy theme identifiers (`notion` -> `hzrukaze`, `notion-dark` -> `hzrukaze-dark`) in storage persistence and CSS data-theme attributes. For `glassmorphism`, the theme SHALL render a deep ink night stage (`#0B1322`), uncolored semi-transparent glass cards (`bg-white/5` ~ `bg-white/12`), `backdrop-blur-[60px]`, `backdrop-saturate-[180%]`, a single champagne gold (`#E4B863`) accent, and an atmospheric SVG grain noise overlay without altering existing UI layout or component positions. The Skills Registry and MCP Servers sections in AI Settings SHALL adopt compact responsive layouts with vertical scroll constraints (`max-h-80` and `max-h-60`) to accommodate extensive configurations without overrunning screen height. The Skills Registry SHALL provide instant search filtering, active count badges, and an interactive drag-and-drop / click-to-upload dropzone supporting Markdown (`.md`) skill files. When a user drags or uploads a file:
1. If the file is not a Markdown file (`.md`), the system SHALL reject the upload and display an error toast.
2. If the file is a Markdown file but lacks valid skill metadata (name or description in frontmatter/content), the system SHALL reject the upload and display a format error toast.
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
At the bottom of `SettingsView`, the system SHALL render a dedicated About card displaying the official project logo, name `hzrukazeCockpit (智能运维驾驶舱与多 Agent 协同编排平台)`, version `1.13.2`, core architecture summary, and copyright.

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
