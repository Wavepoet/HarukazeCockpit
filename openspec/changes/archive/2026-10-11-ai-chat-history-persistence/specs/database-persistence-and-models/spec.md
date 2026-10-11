# Spec Delta

## MODIFIED Requirements

### Requirement: Command Execution and Audit Log Entity Model
The system SHALL define a declarative entity model `CommandAuditLog` under `app.models.audit_log` recording command execution records, operator identity, associated workflow trace ID, matched rule ID, verdict action, exit code, execution duration, reference to raw PTY log files, and an optional conversational session reference `session_id` to establish traceability back to AI interaction contexts.

#### Scenario: Logging command execution outcome
- **WHEN** an automated or manual command execution finishes
- **THEN** an audit log entry SHALL be recorded linking the device ID, operator, command text, exit code, and log file path with millisecond precision.

#### Scenario: Associating audit log with conversational session
- **WHEN** a command execution is triggered or evaluated from an AI chat interaction with an active session ID
- **THEN** the recorded audit log entry SHALL persist the `session_id` as an indexed foreign key referencing `chat_sessions.id`.

## ADDED Requirements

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
