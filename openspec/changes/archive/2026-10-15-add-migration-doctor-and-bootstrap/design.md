# Design: System Migration Diagnostics and Self-Bootstrapping

## Context

HarukazeCockpit is an enterprise-grade AI operations cockpit with a hybrid architecture consisting of PostgreSQL 16, OpenBao, Temporal Server & UI, a FastAPI backend (Python 3.12+ / uv), and a Vite/React frontend.
When migrating to another device (e.g. freshly cloned repository on a new machine or testing environment), missing prerequisites, missing `node_modules`, port collisions, or improper permissions cause startup failures that are tedious to diagnose.

See `proposal.md` for motivation and `specs/` for behavioral requirements.

## Goals / Non-Goals

**Goals:**
- **Instant Pre-flight Verification (< 1s)**: Provide `./doctor.sh` that checks host readiness (Docker daemon, Python/uv, Node/npm, frontend dependency tree, storage permissions, port collisions) before launching anything.
- **Instant Live Smoke Verification (< 2s)**: Provide `./doctor.sh --smoke` that tests live TCP/HTTP responsiveness of Postgres, OpenBao, Temporal, FastAPI, and Vite.
- **Zero-Config Self-Bootstrapping**: Enhance `start.sh` to automatically install missing frontend `node_modules`, create storage directories with correct permissions, and prevent startup on port collision.
- **Zero External Tool Dependency for Doctor**: `doctor.sh` must be a pure POSIX/Bash script that executes without needing Python or Node pre-installed, ensuring it runs on the barest host.

**Non-Goals:**
- Heavy container-in-container or multi-node Kubernetes provisioning.
- Slow end-to-end integration test runners (Playwright UI tests) during migration checks.
- Modifying backend database schemas or business domain logic.

## Decisions

### Decision 1: Pure Bash Shell Implementation for `doctor.sh`
- **Choice**: Implement `doctor.sh` in standard Bash without Python or Node dependencies.
- **Rationale**: If a new machine lacks Python or Node, a Python-based diagnostic tool would crash before diagnosing the host. Bash is natively available on Linux and macOS, allowing pre-flight validation to run immediately after `git clone`.
- **Alternatives Considered**:
  - *Python CLI (`python -m scripts.doctor`)*: Rejected because if Python or uv is not yet installed on the new machine, the user cannot run the doctor.
  - *Dockerized doctor*: Rejected because it requires Docker to already be installed, running, and able to pull images, defeating the purpose of checking if Docker is ready.

### Decision 2: Subcommand Interface (`check` vs `--smoke`)
- **Choice**:
  - `./doctor.sh` (default or `check`): Pre-flight static & environment diagnostics.
  - `./doctor.sh --smoke` (or `smoke`): Active service health and probe verification.
- **Rationale**: Clean separation between "Can I start the system on this machine?" and "Is the system currently running properly?".

### Decision 3: Port and Socket Probing Technique
- **Choice**: Multi-layer socket test using Bash `/dev/tcp`, falling back to `ss`, `lsof`, or `netstat`.
- **Rationale**: Native Bash `/dev/tcp/host/port` avoids spawning external subprocesses and executes in sub-millisecond time. Standard timeout wrappers (`timeout 1` or subshell read) prevent hanging when a port is firewalled.

### Decision 4: Automatic Frontend Dependency Provisioning in `start.sh`
- **Choice**: In `start.sh`, check if `src/frontend/node_modules` exists. If absent, prompt and automatically run `npm install` (or `npm ci`).
- **Rationale**: Solves the #1 migration failure point where a developer clones the repo and runs `./start.sh` without knowing they had to `cd src/frontend && npm install`.

## Risks / Trade-offs

- **[Risk]** Network offline during first-run bootstrap when `node_modules` is missing.
  - **Mitigation**: `doctor.sh` explicitly highlights whether `node_modules` is installed, and `start.sh` catches `npm install` failures with an actionable offline/cache recommendation.
- **[Risk]** Port 5432 or 8000 used by another background service on developer's machine.
  - **Mitigation**: `doctor.sh` identifies the specific conflicting port and prints the process ID/name, recommending either stopping the external service or updating configuration.
