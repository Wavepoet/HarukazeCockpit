# Design: Frontend-Backend E2E Integration & Lifecycle Scripts

## Context

See `proposal.md` for overall motivation.
Currently, the FastAPI backend routes and database schemas are fully implemented in Python, and the Vue 3 + Vite HUD frontend is running. The Vite dev server proxies `/api` and `/ws` to port 8000. However, when switching the frontend to Live mode (`isMockMode = false`), subtle contract mismatches (paginated payload wrapping `{ items, total }`, parameter format in rule synchronization, audit logs endpoint route) cause runtime errors. Furthermore, starting the full stack requires manually executing multi-step Docker, migration, and daemon commands across multiple terminals.

## Goals / Non-Goals

**Goals:**
- Provide a robust root-level `start.sh` script to boot PostgreSQL in Docker, await database availability, execute Alembic migrations, launch the FastAPI uvicorn daemon, and ensure the Vite frontend is serving.
- Provide a reliable root-level `stop.sh` script to cleanly stop background processes via PID tracking and stop the PostgreSQL container.
- Update `src/frontend/src/api/client.ts` to seamlessly adapt FastAPI JSON schemas (paginated lists, query string params, approval decisions).
- Update `README.md` with clear operational documentation.

**Non-Goals:**
- Altering backend database schemas or rewriting SQLAlchemy models.
- Modifying UI component layouts or theming tokens.
- Deploying multi-node production Kubernetes / cloud infrastructure.

## Decisions

### 1. Process Management for `start.sh` and `stop.sh`
- **Choice**: Store background daemon PIDs in root dotfiles (`.backend.pid`, `.frontend.pid`) and redirect logs to `data/logs/backend.log` and `data/logs/frontend.log`.
- **Rationale**: Keeps the terminal uncluttered while providing observable, inspectable logs. In `stop.sh`, gracefully send `SIGTERM` to recorded PIDs, with fallback port inspection (`lsof` / `fuser` / `ss`) to clean up orphaned processes on ports 8000 and 5173.
- **Alternatives considered**:
  - `foreman` / `supervisord` / `pm2`: Adds external tool dependencies that may not be installed. Pure bash POSIX scripts require only standard Linux system tools (`bash`, `curl`, `kill`).

### 2. Database Readiness Check
- **Choice**: Loop with `docker exec hzrukaze-postgres pg_isready -U postgres -d postgres` and TCP port check (`nc` / python socket) with a 30-second timeout before running Alembic migrations.
- **Rationale**: Prevents race conditions where Alembic or uvicorn tries to connect before PostgreSQL has finished initializing `01-init-db.sh` and `02-init-tables.sql`.

### 3. Frontend API Client Schema Adapter Pattern
- **Choice**: Keep view components untouched and implement the contract adaptation entirely within `src/frontend/src/api/client.ts`.
- **Rationale**: Views already interact cleanly with Pinia stores (`deviceStore`, `ruleStore`, `workflowStore`, `auditStore`), which consume `api.getDevices()`, `api.getRules()`, etc. Adapting response shapes in `client.ts` keeps views completely decoupled from whether data comes from Mock memory or FastAPI REST.

### 4. Port Preservation for Frontend
- **Choice**: In `start.sh`, check if Vite is already running on port 5173 (e.g. from an existing terminal). If already responding on 5173, reuse it without restarting; if not, launch `npm run dev --prefix src/frontend`.
- **Rationale**: Prevents Vite from creating conflicting server instances or assigning alternate ports like 5174.

## Risks / Trade-offs

- **[Risk]** Port 5432 or 8000 occupied by conflicting host services.
  → *Mitigation*: `start.sh` verifies port availability early and prints actionable error diagnostics if a non-project process occupies the port.
- **[Risk]** Missing `uv` or `docker` binaries on user system.
  → *Mitigation*: `start.sh` validates prerequisites upfront with informative installation instructions.
- **[Risk]** Disconnected WebSocket in Web-PTY if device ID is string.
  → *Mitigation*: `client.ts` and `WebPtyTerminalView.vue` map device ID to numeric primary key corresponding to `DeviceAsset.id` in PostgreSQL.
