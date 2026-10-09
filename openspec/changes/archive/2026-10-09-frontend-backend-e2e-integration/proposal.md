# Proposal: Frontend-Backend End-to-End Integration and One-Click Orchestration

## Why

hzrukazeCockpit currently operates in frontend Mock mode with high-fidelity visual mock data, while the FastAPI backend, SQLAlchemy database models, and PostgreSQL infrastructure scripts are fully built and tested in isolation. Operators and developers require a seamless, one-click mechanism to launch the entire full-stack system (database, backend API, frontend HUD) and verify end-to-end communication without manual multi-terminal coordination or schema mismatch errors.

## What Changes

- **Root One-Click Launch Script (`start.sh`)**:
  - Automatically verifies local prerequisites (`docker`, `uv`, `node`/`npm`).
  - Launches PostgreSQL 16 container (`src/docker-compose/postgres/compose.yaml`) with healthcheck awaiting port 5432.
  - Automatically applies Alembic database migrations (`uv run --project src/backend alembic upgrade head`) to ensure the `change_runs` table and schema versioning are up to date.
  - Launches the FastAPI backend on port 8000 in background with managed PID file (`.backend.pid`) and log streaming to `data/logs/backend.log`.
  - Launches/verifies the Vite frontend dev server on port 5173 with managed PID file (`.frontend.pid`) and log streaming to `data/logs/frontend.log`.
  - Prints an interactive access banner with links to the Web HUD (`http://localhost:5173`) and API Swagger Docs (`http://localhost:8000/docs`).

- **Root One-Click Teardown Script (`stop.sh`)**:
  - Gracefully stops uvicorn backend and vite frontend background processes via tracked PIDs and port guards (8000, 5173).
  - Stops the PostgreSQL docker container gracefully.
  - Cleans up temporary PID tracking files and prints a confirmation status.

- **Frontend API Client Alignment (`src/frontend/src/api/client.ts`)**:
  - Aligns `getDevices()` and `getRules()` to unwrap pagination responses (`DevicePageResponse.items`, `SecurityRulePageResponse.items`) and map platform/category attributes cleanly.
  - Corrects the audit log endpoint path from `/api/v1/audit/logs` to `/api/v1/audit-logs`.
  - Aligns `syncRules` to submit the `direction` parameter as a query string rather than a JSON body.
  - Aligns `dryRun` response parsing (`verdict` -> `overall_verdict`, `details` -> `results`).
  - Aligns approval decisions (`approveGate`, `rejectGate`) to post `{ decision: "APPROVED" | "REJECTED" }` to `/api/v1/approvals/{trace_id}/decision`.
  - Ensures integer device ID mapping for the Web-PTY terminal connection.

- **Documentation Update (`README.md`)**:
  - Adds a dedicated "⚡ 快速上手 (Quick Start)" section documenting `./start.sh` and `./stop.sh`.
  - Documents how to toggle between "Mock 虚拟环回模式" and "Live 网关直连模式" in the Web UI.

## Capabilities

### New Capabilities
*(None; builds upon existing infrastructure and frontend capabilities.)*

### Modified Capabilities
- `web-cockpit-frontend`: Aligns live transport layer contracts in `api/client.ts` to unwrap paginated responses, match FastAPI endpoints (`/audit-logs`, `/approvals/{id}/decision`), and connect real backend data to the HUD views.
- `docker-compose-infra`: Adds root-level automated lifecycle management scripts (`start.sh`, `stop.sh`) coordinating containerized PostgreSQL, Alembic migrations, uvicorn backend, and Vite frontend.

## Impact

- **Affected Files**:
  - `start.sh` (new executable script in repository root)
  - `stop.sh` (new executable script in repository root)
  - `src/frontend/src/api/client.ts` (contract alignment for live mode)
  - `README.md` (quick start & full-stack instructions)
- **APIs & Dependencies**:
  - Connects frontend to existing FastAPI endpoints under `/api/v1/`.
  - Utilizes existing PostgreSQL 16 container, Python `uv`, and Vite dev proxy.
  - No breaking schema changes to backend models or database tables.
