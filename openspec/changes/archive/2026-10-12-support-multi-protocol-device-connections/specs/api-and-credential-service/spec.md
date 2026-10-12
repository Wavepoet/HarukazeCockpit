# Spec Delta

## MODIFIED Requirements

### Requirement: Device Asset Management and Zero-Knowledge Credential Registration
The system SHALL provide REST endpoints for registering, listing, viewing, updating, and deleting device assets across multiple connection protocols (`ssh`, `netconf`, `restconf`, `vendor_api`, `telnet`, `snmp`). When device registration or update includes authentication credentials (such as password, SSH private key, enable password, bearer token, API key, or SNMP community string), the system SHALL store these credentials exclusively in OpenBao KV-v2 vault storage under a dedicated path, storing only the opaque vault path reference `credential_ref` in PostgreSQL. All API responses returning device information SHALL strictly omit credential secrets. The system SHALL provide a `PATCH /api/v1/devices/{device_id}` endpoint to update device fields (including `protocol`, `port`, collection templates, tags, and `protocol_options`), and optionally rotate credentials. The system SHALL provide a `POST /api/v1/devices/{device_id}/test-connection` endpoint to test reachability and authentication against managed devices using their designated connection protocol; the probe routine SHALL encapsulate all credential retrieval and protocol handshake exceptions, reliably commit the resulting device status (`online` or `unreachable`) to PostgreSQL, and return a unified response containing `device_id`, `status`, `is_alive`, `success`, `latency_ms`, and `message`.

#### Scenario: Registering device asset with inline credentials
- **WHEN** an operator submits `POST /api/v1/devices` with device details and inline credentials (username and password or private_key)
- **THEN** the system stores the credentials in OpenBao, persists the asset record in PostgreSQL referencing the OpenBao path, and returns a 201 response containing device details without any password or private key fields

#### Scenario: Listing and retrieving device assets
- **WHEN** an operator requests `GET /api/v1/devices` or `GET /api/v1/devices/{device_id}`
- **THEN** the system returns device metadata including name, IP address, port, platform, category, protocol, status, and credential_ref, strictly omitting any plaintext secrets or private keys

#### Scenario: Updating device configuration via PATCH
- **WHEN** an operator submits a `PATCH /api/v1/devices/{device_id}` request with updated fields (such as name, IP, port, protocol, category, collector_template, or tags) and optional new credentials
- **THEN** the system verifies device existence, updates the metadata in PostgreSQL, writes new credentials into OpenBao if provided, and returns the updated device response with status 200 without exposing credentials

#### Scenario: Testing connection with missing or invalid credentials
- **WHEN** a client calls `POST /api/v1/devices/{device_id}/test-connection` on a device with invalid or missing credentials in OpenBao
- **THEN** the system handles the exception gracefully, sets the device status to `unreachable` in PostgreSQL, commits the transaction, and returns HTTP 200 with `success: false`, `is_alive: false`, `status: "unreachable"`, and an informative error message

#### Scenario: Testing connection with reachable device
- **WHEN** a client calls `POST /api/v1/devices/{device_id}/test-connection` on a reachable device with valid credentials
- **THEN** the system verifies the live handshake, updates the device status to `online` in PostgreSQL, commits the transaction, and returns HTTP 200 with `success: true`, `is_alive: true`, `status: "online"`, and measured `latency_ms`

#### Scenario: Registering RESTCONF device with API token in Vault
- **WHEN** an operator registers a device with `protocol: "restconf"`, `port: 443`, and an inline bearer token
- **THEN** the system stores the token in OpenBao under the device secret path, records `protocol: "restconf"` and TLS settings in PostgreSQL, and omits the token from the 201 response.

#### Scenario: Testing connection against RESTCONF device
- **WHEN** an operator calls `POST /api/v1/devices/{device_id}/test-connection` for a RESTCONF asset
- **THEN** the system retrieves the token from OpenBao, executes a lightweight HTTPS probe via `RestconfAdapter.check_alive()`, updates the asset status to `online`, and returns measured latency in milliseconds.
