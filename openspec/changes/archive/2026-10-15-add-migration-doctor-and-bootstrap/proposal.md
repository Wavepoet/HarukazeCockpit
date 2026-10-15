# Proposal: Add System Migration Diagnostics and Self-Bootstrapping

## Why

When hzrukazeCockpit is migrated or cloned to a new machine (e.g., fresh environment, developer workstation, or test server), startup can fail due to missing local prerequisites:
1. `src/frontend/node_modules` does not exist on a fresh clone, causing `start.sh` to immediately fail on `npm run dev`.
2. Port conflicts (5432, 8000, 5173, 8200, 7233) or Docker daemon permission issues go undetected until subservices crash cryptically.
3. Persistent storage directories (`data/storage/openbao`, `data/storage/postgres`) require proper permissions on fresh hosts.

Furthermore, verifying whether the system is healthy and operable on a new device currently requires manual checks or heavy test runs. Users need a **concise, fast, single-command diagnostic tool** (running in 1–2 seconds) that provides instant pre-flight checks and live service smoke verification.

## What Changes

- **Add `doctor.sh` Diagnostic Tool**:
  - **Pre-flight Migration Mode (`./doctor.sh` or `./doctor.sh check`)**: Runs in < 1 second. Checks host OS/arch, Docker daemon accessibility, Python/`uv`, Node/`npm` versions, port availability (5432, 8000, 5173, 8200, 7233, 8088), directory write permissions, and dependency installation status. Outputs a clear visual status matrix with actionable fixes for any failures.
  - **Instant Smoke Mode (`./doctor.sh --smoke`)**: Runs in < 2 seconds. Verifies live service health across PostgreSQL (`pg_isready`), OpenBao (`sys/health`), Temporal (gRPC port 7233 & Web UI 8088), FastAPI backend (`/api/v1/health`), and Vite frontend (HTTP 200/HTML ping).
  - **Non-zero exit codes**: Facilitates automated CI/CD and pre-flight validation scripts.
- **Enhance `start.sh` with Zero-Config Self-Bootstrapping**:
  - Automatically detect if `src/frontend/node_modules` is missing and run `npm install` before launching Vite.
  - Pre-create and ensure appropriate read/write permissions for `data/storage/openbao`, `data/storage/postgres`, and `data/logs`.
  - Validate core port availability before launching services to prevent hard-to-debug port collision crashes.
  - Provide an option to run quick health diagnostics post-startup.

## Capabilities

### New Capabilities
- `system-migration-and-diagnostics`: Defines the specification for the fast, standalone system diagnostic and migration readiness tool (`doctor.sh`), supporting pre-flight environment checks and live smoke health probes.

### Modified Capabilities
- `docker-compose-infra`: Updates the root startup orchestration requirements to include automatic dependency bootstrapping (frontend `node_modules` auto-install) and pre-flight permission/port safeguards in `start.sh`.

## Impact

- **Affected files**:
  - `doctor.sh` (new root executable)
  - `start.sh` (enhanced self-bootstrapping and safeguards)
  - Documentation/README (clarified migration instructions)
- **Breaking changes**: None. Fully backward-compatible with existing development workflows.
