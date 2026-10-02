# Spec Delta

## ADDED Requirements

### Requirement: Asynchronous Change Run Execution and CQRS Projection
The system SHALL provide `POST /api/v1/runs` to asynchronously initiate change execution on managed target devices via Temporal `DeviceChangeWorkflow`. The system SHALL persist an initial single-row snapshot record in `change_runs` with status `INIT`, progress 0, and return an HTTP `202 Accepted` response containing the unique `trace_id` and a `Location: /api/v1/runs/{trace_id}` header. The system SHALL provide `GET /api/v1/runs` for paginated filtering and `GET /api/v1/runs/{trace_id}` for inspecting run state.

#### Scenario: Submitting a valid asynchronous change run
- **WHEN** an operator posts a change request with `device_id`, list of commands, and `operator` identity to `POST /api/v1/runs`
- **THEN** the system generates a unique `trace_id`, enqueues the `DeviceChangeWorkflow`, inserts a row in `change_runs`, and returns `202 Accepted` with the trace_id and location header

#### Scenario: Querying change runs with status filter
- **WHEN** an operator requests `GET /api/v1/runs?status=AWAITING_APPROVAL&limit=10`
- **THEN** the system queries the `change_runs` table using indexed columns and returns a paginated list of matching run summaries

### Requirement: Real-Time Run Progress Streaming via Server-Sent Events
The system SHALL provide a real-time progress streaming endpoint at `GET /api/v1/runs/{trace_id}/events` adhering to `text/event-stream` (Server-Sent Events). The system SHALL query the in-memory workflow execution status, broadcast state transitions, current steps, and progress percentages (0-100) to connected clients, and emit a terminal event before closing the stream when the run completes, fails, or rolls back.

#### Scenario: Client streams progress of an active change run
- **WHEN** a client connects to `GET /api/v1/runs/{trace_id}/events`
- **THEN** the system establishes a persistent SSE connection and streams progress updates and status changes as delta events until the workflow terminates

#### Scenario: Stream terminates on workflow completion
- **WHEN** the target workflow reaches a terminal status (`COMPLETED`, `FAILED`, `ROLLED_BACK`)
- **THEN** the system emits a final `event: finish` payload containing the final status and gracefully closes the SSE response

### Requirement: Human Operator Approval and Rollback Decision Gate
The system SHALL expose endpoints to list pending approval gates and submit operator decisions. The system SHALL provide `GET /api/v1/approvals/pending` to query runs awaiting approval, `POST /api/v1/approvals/{trace_id}/decision` to signal approval or rejection, and `POST /api/v1/runs/{trace_id}/rollback-confirm` to signal operator confirmation or cancellation of Saga compensation.

#### Scenario: Listing pending approvals
- **WHEN** an operator calls `GET /api/v1/approvals/pending`
- **THEN** the system returns all change runs currently in `AWAITING_APPROVAL` status with device details and commands pending execution

#### Scenario: Approving a pending change run
- **WHEN** an operator submits `POST /api/v1/approvals/{trace_id}/decision` with decision `"APPROVED"` and approver name
- **THEN** the system dispatches the `approval_decision` Signal to the Temporal workflow, updates the `change_runs` record, and returns a 200 OK response

#### Scenario: Confirming a Saga rollback
- **WHEN** an operator submits `POST /api/v1/runs/{trace_id}/rollback-confirm` with confirmed `true`
- **THEN** the system dispatches the `confirm_rollback` Signal to the suspended workflow to initiate reverse compensation

### Requirement: Security Rules Management and Dry-Run Sandbox Evaluation
The system SHALL provide REST endpoints for managing security rules in the database store (`/api/v1/rules`), triggering bi-directional file synchronization (`/api/v1/rules/sync`), and performing zero-side-effect pre-flight rule evaluation (`POST /api/v1/rules/dry-run`).

#### Scenario: Executing dry-run pre-flight check
- **WHEN** a client submits `POST /api/v1/rules/dry-run` with candidate commands and target device ID
- **THEN** the system evaluates the commands against the active rule engine without executing them on any device and returns the action verdict (`ALLOW`, `BLOCK`, `REQUIRE_APPROVAL`), matched rule IDs, and risk score

#### Scenario: Synchronizing rules between DB and filesystem
- **WHEN** an operator invokes `POST /api/v1/rules/sync`
- **THEN** the system triggers `RuleSyncService` to synchronize database rule rows with disk YAML files and returns the synchronization summary
