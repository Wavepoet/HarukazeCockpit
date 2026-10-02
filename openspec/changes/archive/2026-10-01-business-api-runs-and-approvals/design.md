# Design: Business RESTful API, Change Runs and Operator Approvals (Part 5.1)

## Context

See `proposal.md` for background and motivation.
The system possesses working database models (`assets`, `rules`, `audit_logs`), multi-protocol device adapters, a lightweight rule engine, and Temporal workflows (`DeviceChangeWorkflow`) with Saga compensation and operator approval gates. Currently, `src/backend/app/api/v1` only exposes basic endpoints (`health`, `devices`, `audit_logs`). 

To support the Cockpit Web HUD (Part 6) and external tooling, Part 5.1 introduces unified RESTful endpoints, a lightweight CQRS read model, and real-time SSE progress streaming.

## Goals / Non-Goals

**Goals:**
- Provide asynchronous change run submission via `POST /api/v1/runs` returning `202 Accepted` and enqueuing Temporal workflows.
- Implement a high-performance single-row CQRS projection table (`change_runs`) updated only on workflow milestone transitions.
- Expose real-time progress events over SSE (`GET /api/v1/runs/{trace_id}/events`) with zero external broker dependencies.
- Deliver operator approval endpoints (`GET /api/v1/approvals/pending`, `POST /api/v1/approvals/{trace_id}/decision`) and Saga rollback confirmation (`POST /api/v1/runs/{trace_id}/rollback-confirm`).
- Provide complete security rule CRUD, DB-file synchronization, and zero-side-effect dry-run evaluation endpoints (`/api/v1/rules`).

**Non-Goals:**
- Real-time interactive Web-PTY terminal streaming over WebSocket (`/ws/v1/pty/{device_id}`) is explicitly deferred to Part 5.2.
- Multi-region or multi-worker Redis Pub/Sub brokers (the single-node Docker Compose setup relies on direct Temporal queries).

## Decisions

### Decision 1: Single-Row CQRS Projection Table (`change_runs`)
- **Rationale**: Storing every activity execution, command output, and step log in relational database tables causes massive write amplification and table bloat. A flat, single-row table containing only 10 compact scalar columns (`trace_id`, `device_id`, `operator`, `status`, `current_step`, `progress`, `commands_count`, `snapshot_diff_ref`, `log_file_path`, `error_summary`, `created_at`, `updated_at`) indexed by `(status, created_at)` enables sub-millisecond pagination and SQL JOINs against the `assets` table.
- **Alternatives Considered**:
  - *Fine-grained activity log tables (`run_activities`)*: High database write contention and rapid disk bloat.
  - *Direct Temporal Visibility query only*: Incapable of relational JOINs with internal asset properties (e.g. site, vendor, model).
  - *Reusing `audit_logs` via `DISTINCT ON`*: Query performance degrades linearly as millions of audit entries accumulate.

### Decision 2: Zero-Broker SSE Progress Polling
- **Rationale**: For `GET /api/v1/runs/{trace_id}/events`, the FastAPI endpoint queries `workflow.query("get_current_status")` on an async cadence (0.8s) while the connection remains open. When `progress` or `status` changes, it pushes a delta event. On terminal states (`COMPLETED`, `FAILED`, `ROLLED_BACK`), it pushes `event: finish` and closes the stream.
- **Alternatives Considered**:
  - *Redis Pub/Sub*: Requires deploying and maintaining an extra Redis container and client libraries.
  - *In-memory Python `asyncio.Queue`*: Fails when Worker runs in a separate process (`python -m app.temporal.worker`) from FastAPI.

### Decision 3: Large Artifact Storage Decoupled to Filesystem
- **Rationale**: Detailed terminal outputs, configuration diffs, and snapshot payloads are stored directly in `./data/logs/` and `./data/snapshots/` using SHA-256 hash naming. The database only retains the relative path and hash pointers.
- **Alternatives Considered**:
  - *Storing full command stdout in PostgreSQL `TEXT`/`JSONB` columns*: Bloats table storage and exhausts PostgreSQL buffer pool memory.

### Decision 4: Signal Dispatching for Operator Approvals & Rollback Confirm
- **Rationale**: Approvals and rollback decisions map directly to Temporal Signals (`approval_decision` and `confirm_rollback`). The API retrieves the workflow handle via `trace_id` and invokes `.signal()`, immediately updating the local `change_runs` row for responsive UI updates.

### Decision 5: Phased Roadmap Separation (Part 5.1 vs Part 5.2)
- **Rationale**: Splitting REST/SSE/Approvals (Part 5.1) from Web-PTY WebSocket & Line-Buffer command interception (Part 5.2) isolates risk and allows the frontend dashboard and task management to be developed and tested immediately.

## Risks / Trade-offs

- **[Risk] High concurrency on SSE Temporal Queries**: Multiple concurrent browser tabs polling Temporal could stress the Temporal frontend gRPC service.
  - *Mitigation*: The Cockpit is an internal infrastructure console with low operator concurrency (typically 1–10 operators). Cadence is throttled to 0.8s, and streams auto-terminate upon workflow completion.
- **[Risk] Status Desynchronization**: If the `record_run_milestone` activity fails, `change_runs` could lag behind the actual workflow status.
  - *Mitigation*: The activity uses standard retry policies. Furthermore, `GET /api/v1/runs/{trace_id}` falls back to query Temporal directly if the workflow is still running.

## Migration Plan

1. Generate and apply the Alembic migration script for `change_runs`.
2. Implement and register the `record_run_milestone` activity in Temporal worker.
3. Update `DeviceChangeWorkflow` to call `record_run_milestone` on phase transitions.
4. Implement API routes (`runs.py`, `approvals.py`, `rules.py`) and aggregate into `api_router`.
5. Run full test suite including unit, API integration, and Temporal workflow tests.
