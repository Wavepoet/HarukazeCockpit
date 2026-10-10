# Spec Delta: api-and-credential-service

## MODIFIED Requirements

### Requirement: Device Asset Management and Zero-Knowledge Credential Registration
The system SHALL provide REST endpoints for registering, listing, viewing, updating, and deleting device assets. When device registration or update includes authentication credentials (such as password, SSH private key, or enable password), the system SHALL store these credentials exclusively in OpenBao KV-v2 vault storage under a dedicated path, storing only the opaque vault path reference `credential_ref` in PostgreSQL. All API responses returning device information SHALL strictly omit credential secrets. The system SHALL provide a `PATCH /api/v1/devices/{device_id}` endpoint to update device fields, collection templates, tags metadata, and optionally rotate credentials.

#### Scenario: Registering device asset with inline credentials
- **WHEN** an operator submits `POST /api/v1/devices` with device details and inline credentials (username and password or private_key)
- **THEN** the system stores the credentials in OpenBao, persists the asset record in PostgreSQL referencing the OpenBao path, and returns a 201 response containing device details without any password or private key fields

#### Scenario: Listing and retrieving device assets
- **WHEN** an operator requests `GET /api/v1/devices` or `GET /api/v1/devices/{device_id}`
- **THEN** the system returns device metadata including name, IP address, port, platform, category, status, extra_metadata (containing tags and collector_template), and credential_ref, strictly omitting any plaintext secrets or private keys

#### Scenario: Updating device configuration via PATCH
- **WHEN** an operator submits a `PATCH /api/v1/devices/{device_id}` request with updated fields (such as name, IP, port, category, collector_template, or tags) and optional new credentials
- **THEN** the system verifies device existence, updates the metadata in PostgreSQL, writes new credentials into OpenBao if provided, and returns the updated device response with status 200 without exposing credentials
