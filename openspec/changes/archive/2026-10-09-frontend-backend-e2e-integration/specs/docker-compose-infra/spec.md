# Spec Delta: docker-compose-infra

## ADDED Requirements

### Requirement: Root Lifecycle Scripts for Development Orchestration
The repository SHALL provide root-level POSIX-compliant shell scripts (`start.sh` and `stop.sh`) that coordinate local Docker infrastructure, database schema synchronization, FastAPI backend execution, and Vite frontend services for end-to-end local operation.

#### Scenario: One-click system startup via start.sh
- **WHEN** operator executes `./start.sh` from the repository root
- **THEN** the script verifies required tools (`docker`, `uv`, `node`/`npm`), boots the PostgreSQL 16 container, waits until the database accepts TCP connections on port 5432, applies pending Alembic migrations, starts the FastAPI backend on port 8000, starts or verifies the Vite frontend server on port 5173, stores process PIDs in `.backend.pid` and `.frontend.pid`, and outputs an operational access banner

#### Scenario: One-click system teardown via stop.sh
- **WHEN** operator executes `./stop.sh` from the repository root
- **THEN** the script terminates the background backend and frontend processes tracked by `.backend.pid` and `.frontend.pid` (or listening on ports 8000 and 5173), shuts down the PostgreSQL container, removes PID state files, and outputs a clean termination summary
