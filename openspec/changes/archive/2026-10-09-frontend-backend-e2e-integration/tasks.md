# Tasks

## 1. Lifecycle Orchestration Scripts

- [x] 1.1 Implement `start.sh` in repository root with prerequisite checks (`docker`, `uv`, `node`/`npm`), PostgreSQL container startup, Alembic migrations, FastAPI uvicorn daemon launch, and Vite dev server verification
- [x] 1.2 Implement `stop.sh` in repository root with graceful PID termination (`.backend.pid`, `.frontend.pid`), fallback port sweep (8000, 5173), and PostgreSQL container shutdown
- [x] 1.3 Grant executable permissions (`chmod +x start.sh stop.sh`) and verify syntax with `bash -n start.sh stop.sh`

## 2. Frontend API Client Contract Alignment

- [x] 2.1 Update `getDevices()` and `getRules()` in `src/frontend/src/api/client.ts` to unwrap paginated responses (`res.items`) and map platform/host attributes
- [x] 2.2 Update `getAuditLogs()` in `src/frontend/src/api/client.ts` to query `/api/v1/audit-logs` and extract `res.items`
- [x] 2.3 Update `syncRules()`, `dryRun()`, and `approveGate()` / `rejectGate()` in `src/frontend/src/api/client.ts` to match FastAPI query params and `/decision` request bodies
- [x] 2.4 Run `npm run build` in `src/frontend` to ensure 0 TypeScript/Vite compilation errors

## 3. Documentation Update

- [x] 3.1 Update `README.md` to add the "⚡ 快速上手 (Quick Start)" section documenting `./start.sh` and `./stop.sh`, and explain the Live/Mock mode toggle

## 4. End-to-End System Verification

- [x] 4.1 Execute `./start.sh` to boot the full stack, verify health probe at `http://localhost:8000/api/v1/health`, and ensure tables are migrated
- [x] 4.2 Verify live API responses for `/api/v1/devices`, `/api/v1/rules`, and `/api/v1/audit-logs`
- [x] 4.3 Execute `./stop.sh` and confirm all background daemons and Docker containers terminate cleanly
