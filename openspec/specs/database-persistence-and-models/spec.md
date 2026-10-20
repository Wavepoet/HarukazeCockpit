# database-persistence-and-models Specification

## Purpose

Defines the asynchronous database persistence layer, core domain entity models (managed device assets, security rules, command execution audit logs), and Alembic migration toolchain for the HarukazeCockpit backend service.

## Requirements

### Requirement: Asynchronous Database Connection and Session Management
The backend service SHALL establish asynchronous database connectivity to PostgreSQL using SQLAlchemy 2.0 with the asyncpg driver, exposing an async session dependency generator with connection pooling and graceful resource disposal during application shutdown.

#### Scenario: Session acquisition and transactional commit
- **WHEN** an application component requests a database session via the session dependency generator
- **THEN** it SHALL provide an active `AsyncSession` capable of executing async queries and committing transactions without blocking the async event loop.

#### Scenario: Connection pool cleanup on application shutdown
- **WHEN** the FastAPI application lifecycle triggers shutdown
- **THEN** the database engine SHALL safely dispose of all active and pooled connections.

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

### Requirement: Security Defense and Audit Rule Entity Model
The system SHALL define a declarative entity model `SecurityRule` under `app.models.security_rule` representing real-time command interception and static code audit rules with rule ID, defense layer, target category, platform scope, pattern type, matching expression, decision action, and risk level.

#### Scenario: Storing and indexing security rule
- **WHEN** a security rule is inserted into the database
- **THEN** it SHALL store rule metadata including unique `rule_id`, action (`ALLOW`/`BLOCK`/`REQUIRE_APPROVAL`), risk level, and enabled status.

#### Scenario: JSON field persistence for platform and environment scopes
- **WHEN** a security rule specifies multiple target platforms or environment scopes
- **THEN** the model SHALL store these scopes as JSON arrays and deserialize them as native Python lists.

### Requirement: Command Execution and Audit Log Entity Model
The system SHALL define a declarative entity model `CommandAuditLog` under `app.models.audit_log` recording command execution records, operator identity, associated workflow trace ID, matched rule ID, verdict action, exit code, execution duration, reference to raw PTY log files, and an optional conversational session reference `session_id` to establish traceability back to AI interaction contexts.

#### Scenario: Logging command execution outcome
- **WHEN** an automated or manual command execution finishes
- **THEN** an audit log entry SHALL be recorded linking the device ID, operator, command text, exit code, and log file path with millisecond precision.

#### Scenario: Associating audit log with conversational session
- **WHEN** a command execution is triggered or evaluated from an AI chat interaction with an active session ID
- **THEN** the recorded audit log entry SHALL persist the `session_id` as an indexed foreign key referencing `chat_sessions.id`.

### Requirement: AI Chat Session and Message Entity Models
The system SHALL define declarative entity models `ChatSession` and `ChatMessage` under `app.models.chat` storing conversational session containers and sequential message items with PostgreSQL relationship mapping and cascade deletion.

#### Scenario: Persisting new chat session container
- **WHEN** an operator initiates a new conversation session
- **THEN** the system SHALL create a `ChatSession` record storing unique UUID primary key, title, agent mode (`single` or `dual`), optional target device ID foreign key, summary, message counter, and UTC timestamps.

#### Scenario: Appending sequential chat messages
- **WHEN** user prompts or assistant streaming responses complete within a session
- **THEN** the system SHALL persist `ChatMessage` records storing sequence index, role (`user`, `assistant`, `system`), text content, optional reasoning content, and JSONB extra metadata (containing gate status, code blocks, and agent metadata).

#### Scenario: Cascade deletion on session removal
- **WHEN** a `ChatSession` is deleted from the database
- **THEN** all associated `ChatMessage` records linked to that session ID SHALL be automatically removed by database cascade without orphan rows.


### Requirement: Database Schema Migration Support with Alembic
The backend service workspace SHALL integrate Alembic for versioned asynchronous database schema migrations, configured to read application database settings and automatically generate migration revisions for all declared entity models.

#### Scenario: Generating schema migration revisions
- **WHEN** the migration command `alembic revision --autogenerate` is executed
- **THEN** Alembic SHALL detect all tables defined under `app.models` and produce a versioned migration script.

#### Scenario: Executing schema upgrade against PostgreSQL
- **WHEN** `alembic upgrade head` is executed against the database
- **THEN** it SHALL apply pending migrations and create the tables with all specified columns, indexes, and constraints.
