# Spec Delta

## MODIFIED Requirements

### Requirement: Device Connection Configuration and Health Probing
The system SHALL provide a Connection Configuration workspace (`ConnectionConfigView`) allowing operators to register new device connection profiles across multiple protocols (`SSH`, `NETCONF`, `RESTCONF`, `Vendor REST API`, `Telnet`, `SNMP`), view the Connected Devices Table (`连接设备表 (Connected Devices Table)`) fetched reactively on component mount, edit existing device configurations, and execute instant connection probes directly against backend endpoints. In the device creation and editing modal:
1. The modal SHALL provide a protocol selector; selecting a protocol SHALL automatically synchronize the management port to the protocol's default port (`SSH: 22`, `NETCONF: 830`, `RESTCONF: 443`, `Vendor REST: 443`, `Telnet: 23`, `SNMP: 161`) unless a non-default custom port has been explicitly entered by the operator.
2. The modal SHALL dynamically render a protocol-tailored parameter card exposing only relevant credential and transport parameters (SSH password/key and enable privilege secret; NETCONF transport and datastore; RESTCONF token/basic credentials and self-signed certificate toggle; Vendor REST preset; Telnet plaintext warning and character set; SNMP community and version).
3. In the Connected Devices Table, the system SHALL render distinct glowing protocol badges (`SSH:22`, `NETCONF:830`, `RESTCONF:443`, `TELNET:23`, etc.) and SHALL conditionally display the "Open Terminal" button only for interactive CLI stream protocols (`SSH`, `Telnet`), disabling or replacing the button with an RPC/API probe trigger for non-CLI protocols.
4. Tag selection SHALL provide a dynamic filterable dropdown showing existing system tags with typing filter and Enter key creation, without static hardcoded preset tags.
5. Upon completing a single or bulk connection probe, the system SHALL immediately update the target device's reactive `status` in `deviceStore` to match the probe verdict (`online` or `offline`), preventing state desynchronization upon page refresh.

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

#### Scenario: Switching protocol dynamically updates default port and parameters
- **WHEN** an operator selects `RESTCONF` in the device creation modal
- **THEN** the form SHALL automatically set the port to 443, hide the SSH private key and enable password fields, and display the RESTCONF token input, base path, and self-signed certificate toggle.

#### Scenario: Displaying protocol badge and conditional terminal action
- **WHEN** the Connected Devices Table lists a RESTCONF or SNMP device
- **THEN** the row SHALL render a distinct protocol badge and the action column SHALL not provide an active interactive Web-PTY terminal launch button.
