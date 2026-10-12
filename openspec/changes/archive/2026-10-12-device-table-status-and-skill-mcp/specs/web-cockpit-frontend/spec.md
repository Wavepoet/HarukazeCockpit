# Spec Delta

## MODIFIED Requirements

### Requirement: Device Connection Configuration and Health Probing
The system SHALL provide a Connection Configuration workspace (`ConnectionConfigView`) allowing operators to register new device connection profiles (SSH/NETCONF credentials, port, platform type, collector templates, tags), view the Connected Devices Table (`连接设备表 (Connected Devices Table)`) fetched reactively on component mount, edit existing device configurations, and execute instant connection probes directly against backend endpoints. In the device form, tag selection SHALL provide a dynamic filterable dropdown showing existing system tags with typing filter and Enter key creation, without static hardcoded preset tags. Upon completing a single or bulk connection probe, the system SHALL immediately update the target device's reactive `status` in `deviceStore` to match the probe verdict (`online` or `offline`), preventing state desynchronization upon page refresh.

#### Scenario: Testing device connectivity
- **WHEN** user clicks "Test Connection" on any registered device card or table row
- **THEN** the system issues a `POST` request to `/api/v1/devices/{id}/test-connection`, updates the target device's reactive status in `deviceStore` immediately, and displays actual latency, handshake verification status, and authentication verdict

#### Scenario: Creating device asset in Live mode
- **WHEN** user submits a new device form in Live mode
- **THEN** the system dispatches a `POST` request to `/api/v1/devices`, persists the asset in PostgreSQL, and reloads the device table

#### Scenario: Selecting and filtering tags in device form
- **WHEN** user focuses on or clicks the tag input field in the device modal
- **THEN** the system displays a dropdown list of available existing tags filtered dynamically by the user's keystrokes, and adds the selected or newly entered tag upon click or Enter keypress

#### Scenario: Editing an existing device configuration
- **WHEN** user clicks "Edit" on a device row in the connected devices table
- **THEN** the system displays an edit modal pre-filled with the device's existing name, IP, port, category, collector template, and tags, allowing the operator to modify values and submit a `PATCH` request to update the asset

#### Scenario: Retaining probed offline status after page refresh
- **WHEN** user tests connection on an unreachable device and subsequently refreshes the browser page
- **THEN** the connected devices table retains and displays the device's status as offline based on persisted database state rather than reverting to online

### Requirement: Centralized Settings Management
The system SHALL provide a comprehensive Settings workspace (`SettingsView`) structured into System Settings (skin selection, language preference), AI Settings (LLM API endpoint, API key, model selection, skill switches, MCP servers), Agent Strategy Settings (Agent architecture mode selection between Single Agent and Dual Agent, collaboration mode, reflection depth, risk approval thresholds), and Other Settings (monitoring probe interval, log retention), without any mock runtime toggles. The Skills Registry and MCP Servers sections in AI Settings SHALL adopt compact responsive layouts with vertical scroll constraints (`max-h-80` and `max-h-60`) to accommodate extensive configurations without overrunning screen height. The Skills Registry SHALL provide instant search filtering and active count badges, and the MCP section SHALL provide an inline modal/form to add new endpoints. Both Skills and MCP servers SHALL be persisted in `localStorage`.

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
