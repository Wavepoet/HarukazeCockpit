# Spec Delta

## MODIFIED Requirements

### Requirement: Managed Device Asset Entity Model
The system SHALL define a declarative entity model `DeviceAsset` under `app.models.device` storing managed host and network device connection metadata, unique name/alias, IP address, port, connection protocol (`ssh`, `netconf`, `restconf`, `vendor_api`, `telnet`, `snmp`), category (`server`/`network`), platform type, credential reference, and operational status. All declared columns and schema mutations SHALL be synchronized to PostgreSQL via versioned Alembic migrations.

#### Scenario: Device asset persistence and retrieval
- **WHEN** a new device asset is committed to the database
- **THEN** it SHALL persist with a primary key ID, UTC creation timestamp, and be retrievable by its unique name or IP address.

#### Scenario: Enforcing uniqueness on device alias
- **WHEN** an attempt is made to insert a device with an existing name
- **THEN** the database constraint SHALL reject the duplicate and raise an integrity error.

#### Scenario: Persisting connection protocol with indexed column
- **WHEN** a device asset is persisted with a designated protocol
- **THEN** PostgreSQL SHALL store the protocol in the indexed `protocol` column with default value `'ssh'`, preventing column missing errors on queries.
