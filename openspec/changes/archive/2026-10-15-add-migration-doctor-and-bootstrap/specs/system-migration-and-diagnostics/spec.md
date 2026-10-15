# Spec Delta: system-migration-and-diagnostics

## Purpose

Provides a standalone, ultra-fast diagnostic and migration readiness checking tool (`doctor.sh`) to evaluate environment prerequisites, port availability, and live service health in under two seconds.

## ADDED Requirements

### Requirement: Fast Pre-flight Migration Diagnostics
The repository SHALL provide an executable shell script `doctor.sh` at the project root that performs comprehensive host environment, runtime tool, port availability, and storage directory permission checks in under two seconds without starting any persistent services.

#### Scenario: Running migration pre-flight check on a clean machine
- **WHEN** an operator runs `./doctor.sh` or `./doctor.sh check` from the repository root
- **THEN** the script SHALL inspect operating system information, Docker engine connectivity (`docker info`), `docker compose` availability, Python and `uv` presence, Node.js (>=18) and `npm` availability, readiness of frontend `node_modules`, write permissions on `data/storage` and `data/logs`, and check if required ports (5432, 8000, 5173, 8200, 7233, 8088) are already in use, printing a clear pass/fail status matrix and returning exit code 0 if all critical items pass or non-zero if any required prerequisite is missing.

#### Scenario: Port collision detection during pre-flight
- **WHEN** an operator runs `./doctor.sh` on a machine where one of the required ports (e.g. 5432 or 8000) is occupied by an external service
- **THEN** the script SHALL flag the conflicting port with a clear warning or error message and provide the PID or suggested remediation command to free or configure the port.

### Requirement: Ultra-Fast Live Service Smoke Health Check
The `doctor.sh` diagnostic tool SHALL support a `--smoke` (or `smoke`) flag that verifies end-to-end service connectivity and health across all running infrastructure and application services in under two seconds.

#### Scenario: Running smoke verification on active services
- **WHEN** an operator runs `./doctor.sh --smoke` after executing `./start.sh`
- **THEN** the script SHALL test TCP and HTTP availability for PostgreSQL (`pg_isready`), OpenBao (`/v1/sys/health`), Temporal (gRPC port 7233 and Web UI 8088), FastAPI backend (`/api/v1/health`), and Vite frontend development server (HTTP 200 ping on port 5173), outputting latency and status for each service and returning exit code 0 if all are healthy.

#### Scenario: Smoke verification detects down service
- **WHEN** an operator runs `./doctor.sh --smoke` when one or more services (such as FastAPI backend) are stopped or failing
- **THEN** the script SHALL clearly indicate which service failed to respond, output the corresponding log file path under `data/logs/` for inspection, and return exit code 1.
