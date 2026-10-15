# Spec Delta

## MODIFIED Requirements

### Requirement: Device Asset Management and Zero-Knowledge Credential Registration
The system SHALL provide REST endpoints for registering, listing, viewing, updating, and deleting device assets across multiple connection protocols (`ssh`, `netconf`, `restconf`, `vendor_api`, `telnet`, `snmp`). When device registration or update includes authentication credentials (such as password, SSH private key, enable password, bearer token, API key, or SNMP community string), the system SHALL store these credentials in OpenBao KV-v2 vault storage under a dedicated path, storing the opaque vault path reference `credential_ref` in PostgreSQL. To guarantee durability against container resets, the system SHALL ensure OpenBao utilizes persistent disk storage and SHALL maintain an AES-256-GCM encrypted local fallback in PostgreSQL, automatically rehydrating OpenBao credentials if the Vault secret is missing or lost. All API responses returning device information SHALL strictly omit credential secrets while safely including non-secret identity fields (such as `username`). The system SHALL provide a `PATCH /api/v1/devices/{device_id}` endpoint to update device fields (including `protocol`, `port`, collection templates, tags, and `protocol_options`), and optionally update credentials. When updating credentials, the system SHALL perform an incremental merge with existing secrets, preserving any previously set password or private key if not explicitly overwritten by the update payload. The system SHALL provide a `POST /api/v1/devices/{device_id}/test-connection` endpoint to test reachability and authentication against managed devices using their designated connection protocol; the probe routine SHALL encapsulate all credential retrieval and protocol handshake exceptions, reliably commit the resulting device status (`online` or `unreachable`) to PostgreSQL, and return a unified response containing `device_id`, `status`, `is_alive`, `success`, `latency_ms`, and `message`.

#### Scenario: Registering device asset with inline credentials
- **WHEN** an operator submits `POST /api/v1/devices` with device details and inline credentials (username and password or private_key)
- **THEN** the system stores the credentials in OpenBao, persists the asset record in PostgreSQL referencing the OpenBao path and retaining an encrypted local backup, and returns a 201 response containing device details without any plaintext password or private key fields

#### Scenario: Listing and retrieving device assets
- **WHEN** an operator requests `GET /api/v1/devices` or `GET /api/v1/devices/{device_id}`
- **THEN** the system returns device metadata including name, IP address, port, platform, category, protocol, status, and credential_ref, strictly omitting any plaintext secrets or private keys

#### Scenario: Updating device configuration via PATCH
- **WHEN** an operator submits a `PATCH /api/v1/devices/{device_id}` request with updated fields (such as name, IP, port, protocol, category, collector_template, or tags) and optional partial or empty credentials
- **THEN** the system verifies device existence, updates the metadata in PostgreSQL, and if partial credentials are provided, reads existing secrets from Vault, merges non-empty fields, writes the merged credentials back to Vault without wiping unsupplied passwords, and returns the updated device response with status 200 without exposing credentials

#### Scenario: Updating device without credentials preserves existing vault secrets
- **WHEN** an operator submits a `PATCH /api/v1/devices/{device_id}` request containing only metadata changes and omitting `credentials`
- **THEN** the system updates device metadata without modifying or deleting the existing OpenBao credentials referenced by `credential_ref`

#### Scenario: Testing connection with missing or invalid credentials
- **WHEN** a client calls `POST /api/v1/devices/{device_id}/test-connection` on a device with invalid or missing credentials in OpenBao
- **THEN** the system attempts self-healing from encrypted database backup if available, and if still unreachable, handles the exception gracefully, sets the device status to `unreachable` in PostgreSQL, commits the transaction, and returns HTTP 200 with `success: false`, `is_alive: false`, `status: "unreachable"`, and an informative error message

#### Scenario: Testing connection with reachable device
- **WHEN** a client calls `POST /api/v1/devices/{device_id}/test-connection` on a reachable device with valid credentials
- **THEN** the system verifies the live handshake, updates the device status to `online` in PostgreSQL, commits the transaction, and returns HTTP 200 with `success: true`, `is_alive: true`, `status: "online"`, and measured `latency_ms`

#### Scenario: Registering RESTCONF device with API token in Vault
- **WHEN** an operator registers a device with `protocol: "restconf"`, `port: 443`, and an inline bearer token
- **THEN** the system stores the token in OpenBao under the device secret path, records `protocol: "restconf"` and TLS settings in PostgreSQL, and omits the token from the 201 response.

#### Scenario: Testing connection against RESTCONF device
- **WHEN** an operator calls `POST /api/v1/devices/{device_id}/test-connection` for a RESTCONF asset
- **THEN** the system retrieves the token from OpenBao, executes a lightweight HTTPS probe via `RestconfAdapter.check_alive()`, updates the asset status to `online`, and returns measured latency in milliseconds.
