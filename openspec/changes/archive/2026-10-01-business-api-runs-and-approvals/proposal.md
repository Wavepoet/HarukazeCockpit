# Proposal: Business RESTful API, Change Runs and Operator Approvals (Part 5.1)

## Why

With Parts 0 through 4 completed, the core infrastructure, persistence models, multi-protocol adapters, security rule engine, and Temporal Saga workflows are fully operational and verified by 82 automated tests. However, upper-layer clients (the Web Cockpit HUD and third-party orchestration tools) still lack standardized RESTful endpoints to trigger change workflows, inspect real-time progress via SSE, review pending approvals, and simulate rule matching in a zero-side-effect sandbox.

This change delivers **Part 5.1** of the architecture roadmap: establishing unified business RESTful APIs, a CQRS single-row read model (`change_runs`), real-time SSE progress streaming, an operator approval and rollback confirmation loop, and rule management with dry-run evaluation. Part 5.2 (interactive Web-PTY terminal with live command interception) is intentionally reserved as a subsequent milestone.

## What Changes

- **CQRS Read Model (`change_runs`)**: Create a lightweight, single-row snapshot table in PostgreSQL via Alembic migration, tracking workflow lifecycle milestones (`INIT`, `PRE_CHECK`, `AWAITING_APPROVAL`, `EXECUTING`, `COMPLETED`, `FAILED`, `ROLLED_BACK`) without storing heavy terminal logs or diffs in the database.
- **Workflow Milestone Projection Activity**: Implement `record_run_milestone` activity invoked by `DeviceChangeWorkflow` only on critical phase transitions.
- **Change Run API (`/api/v1/runs`)**:
  - `POST /api/v1/runs`: Asynchronously initiate `DeviceChangeWorkflow`, persist initial `change_runs` record, and return `202 Accepted` with `trace_id` and location header.
  - `GET /api/v1/runs`: Paginated and filtered querying of change runs by device, status, operator, and timestamp.
  - `GET /api/v1/runs/{trace_id}`: Retrieve detailed run metadata, error summaries, and disk artifact pointers.
- **Run Progress Streaming via SSE (`/api/v1/runs/{trace_id}/events`)**:
  - Expose a `text/event-stream` endpoint that periodically queries the Temporal workflow status in memory (0.8s interval) and streams state/progress deltas to clients with zero external message broker dependencies, terminating on workflow completion.
- **Operator Approval and Rollback Signals (`/api/v1/approvals`)**:
  - `GET /api/v1/approvals/pending`: High-speed query for runs in `AWAITING_APPROVAL` status.
  - `POST /api/v1/approvals/{trace_id}/decision`: Accept `APPROVED` or `REJECTED` decision and dispatch `approval_decision` Signal to the Temporal workflow.
  - `POST /api/v1/runs/{trace_id}/rollback-confirm`: Accept operator confirmation (`CONFIRMED` or `CANCELLED`) for Saga rollback and dispatch `confirm_rollback` Signal.
- **Security Rules & Dry-Run API (`/api/v1/rules`)**:
  - Provide CRUD endpoints for security rules in the database store.
  - `POST /api/v1/rules/sync`: Trigger bi-directional synchronization between DB and YAML rules on disk.
  - `POST /api/v1/rules/dry-run`: Execute zero-side-effect command pre-flight evaluation via `DryRunService` returning verdicts, matched rules, and risk tiers.
- **Non-Goals (Part 5.2 Reservation)**: Interactive Web-PTY WebSocket gateway (`/ws/v1/pty/{device_id}`), line buffer parsing, and live enter-key interception/defusal are explicitly deferred to Part 5.2.

## Capabilities

### New Capabilities
<!-- None: Extending existing api-and-credential-service capability -->

### Modified Capabilities
- `api-and-credential-service`: Adding requirements for asynchronous change run execution (`POST /api/v1/runs`), CQRS read model projection (`change_runs`), real-time run progress SSE streaming (`GET /api/v1/runs/{trace_id}/events`), human operator approval and rollback decision gates (`/api/v1/approvals`), and security rules CRUD & Dry-Run pre-flight evaluation API (`/api/v1/rules`, `/api/v1/rules/dry-run`, `/api/v1/rules/sync`).

## Impact

- **Affected Code & APIs**:
  - New DB model: `src/backend/app/models/change_run.py`
  - New Alembic migration for `change_runs`
  - New API routes in `src/backend/app/api/v1/`: `runs.py`, `approvals.py`, `rules.py`
  - Router aggregation in `src/backend/app/api/v1/router.py`
  - New Temporal activity: `src/backend/app/temporal/activities/run_milestone.py`
  - Minor hook in `src/backend/app/temporal/workflows/device_change.py` to invoke milestone recording on status transitions
- **Dependencies**: No new external infrastructure or dependencies required; leverages existing FastAPI, SQLAlchemy Async, Alembic, and Temporal Python SDK.
- **Documentation**: Updates architecture roadmap docs in `docs/markdown/项目制作与编写过程.md` tracking Part 5.1 completion.
