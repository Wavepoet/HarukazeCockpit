# Tasks: Business RESTful API, Change Runs and Operator Approvals (Part 5.1)

## 1. Database Model and Migration for CQRS Read Model

- [x] 1.1 Create `src/backend/app/models/change_run.py` defining the `ChangeRun` SQLAlchemy model with 10 scalar columns and register it in `app.models.__init__.py`
- [x] 1.2 Generate and execute Alembic migration script for `change_runs` table with indexes on `(status, created_at DESC)` and `(device_id, created_at DESC)`

## 2. Temporal Milestone Activity and Workflow Projection

- [x] 2.1 Implement `record_run_milestone` activity in `src/backend/app/temporal/activities/run_milestone.py` performing idempotent single-row upsert into `change_runs`
- [x] 2.2 Register `record_run_milestone` activity in `src/backend/app/temporal/worker.py` and activity barrel file
- [x] 2.3 Update `DeviceChangeWorkflow` in `src/backend/app/temporal/workflows/device_change.py` to invoke `record_run_milestone` on phase transitions (`INIT`, `AWAITING_APPROVAL`, `EXECUTING`, `COMPLETED`, `FAILED`, `ROLLED_BACK`)

## 3. Change Runs and Operator Approval REST Endpoints

- [x] 3.1 Implement `POST /api/v1/runs` in `src/backend/app/api/v1/runs.py` to validate device/credentials, launch `DeviceChangeWorkflow`, insert initial run, and return `202 Accepted`
- [x] 3.2 Implement `GET /api/v1/runs` with pagination and status/device filtering, and `GET /api/v1/runs/{trace_id}` for single run inspection
- [x] 3.3 Implement `GET /api/v1/approvals/pending` in `src/backend/app/api/v1/approvals.py` returning change runs awaiting operator decision
- [x] 3.4 Implement `POST /api/v1/approvals/{trace_id}/decision` to dispatch `approval_decision` Signal to Temporal workflow and update run status
- [x] 3.5 Implement `POST /api/v1/runs/{trace_id}/rollback-confirm` to dispatch `confirm_rollback` Signal to suspended Temporal workflow

## 4. Real-Time Run Progress Streaming via SSE

- [x] 4.1 Implement `GET /api/v1/runs/{trace_id}/events` adhering to `text/event-stream` with async Temporal Query polling (0.8s), delta broadcasting, and terminal event closing

## 5. Security Rules Management and Dry-Run API

- [x] 5.1 Implement `GET /api/v1/rules`, `POST /api/v1/rules`, `PUT /api/v1/rules/{id}`, and `DELETE /api/v1/rules/{id}` in `src/backend/app/api/v1/rules.py`
- [x] 5.2 Implement `POST /api/v1/rules/sync` to trigger bidirectional DB/YAML rule synchronization
- [x] 5.3 Implement `POST /api/v1/rules/dry-run` to execute zero-side-effect rule evaluation via `DryRunService`
- [x] 5.4 Register `runs.router`, `approvals.router`, and `rules.router` into `src/backend/app/api/v1/router.py`

## 6. Automated Testing and Verification

- [x] 6.1 Create `tests/test_runs_and_approvals_api.py` verifying run creation, listing, approval/rejection signals, rollback confirmation, and SSE stream formatting
- [x] 6.2 Create `tests/test_rules_api_and_dry_run.py` verifying rules CRUD, sync endpoint, and dry-run evaluation
- [x] 6.3 Run full test suite (`pytest`) ensuring 100% pass rate across all existing 82 tests plus new Part 5.1 test suites with `ruff` compliance
- [x] 6.4 Append Part 5.1 architecture design, endpoints, and Part 5.2 reservation section to `docs/markdown/项目制作与编写过程.md`
