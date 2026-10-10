# Spec Delta: web-cockpit-frontend

## MODIFIED Requirements

### Requirement: Device Connection Configuration and Health Probing
The system SHALL provide a Connection Configuration workspace (`ConnectionConfigView`) allowing operators to register new device connection profiles (SSH/NETCONF credentials, port, platform type, collector templates, tags), view connected devices fetched reactively on component mount, edit existing device configurations, and execute instant connection probes directly against backend endpoints. In the device form, tag selection SHALL provide a dynamic filterable dropdown showing existing system tags with typing filter and Enter key creation, without static hardcoded preset tags.

#### Scenario: Testing device connectivity
- **WHEN** user clicks "Test Connection" on any registered device card or table row
- **THEN** the system issues a `POST` request to `/api/v1/devices/{id}/test-connection` and displays actual latency, handshake verification status, and authentication verdict

#### Scenario: Creating device asset in Live mode
- **WHEN** user submits a new device form in Live mode
- **THEN** the system dispatches a `POST` request to `/api/v1/devices`, persists the asset in PostgreSQL, and reloads the device table

#### Scenario: Selecting and filtering tags in device form
- **WHEN** user focuses on or clicks the tag input field in the device modal
- **THEN** the system displays a dropdown list of available existing tags filtered dynamically by the user's keystrokes, and adds the selected or newly entered tag upon click or Enter keypress

#### Scenario: Editing an existing device configuration
- **WHEN** user clicks "Edit" on a device row in the connected devices table
- **THEN** the system displays an edit modal pre-filled with the device's existing name, IP, port, category, collector template, and tags, allowing the operator to modify values and submit a `PATCH` request to update the asset
