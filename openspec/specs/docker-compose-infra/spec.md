# docker-compose-infra Specification

## Purpose

Defines the local container infrastructure orchestration for HarukazeCockpit using Docker Compose, providing multi-database persistence, workflow engine, secrets vault, and identity services.

## Requirements

### Requirement: Multi-Database PostgreSQL Service
The Docker Compose environment SHALL orchestrate a PostgreSQL 16 database service located under `src/docker-compose/postgres/` with its dedicated `compose.yaml`, `init-db.sh` for multi-database initialization (`hzrukaze_core`, `temporal`, `temporal_visibility`, `keycloak`), and `postgresql.conf` tuning configuration.

#### Scenario: First-run database initialization
- **WHEN** the PostgreSQL container starts with an empty data volume
- **THEN** it SHALL execute the initialization script and create `hzrukaze_core`, `temporal`, `temporal_visibility`, and `keycloak` databases with configured user access.

#### Scenario: Dedicated configuration isolation
- **WHEN** database engine parameters or init scripts are inspected
- **THEN** they SHALL reside in `src/docker-compose/postgres/` isolated from other services.

### Requirement: Temporal Workflow Engine and Web UI Orchestration
The Docker Compose environment SHALL orchestrate Temporal Server and Temporal Web UI under `src/docker-compose/temporal/` with its dedicated `compose.yaml` and dynamic cluster configuration `dynamicconfig.yaml`, with Web UI mapped to host port 8088.

#### Scenario: Temporal service availability
- **WHEN** the Compose environment is started with `docker compose up -d`
- **THEN** Temporal Server gRPC interface SHALL listen on port 7233 and Temporal Web UI SHALL be accessible on port 8088.

### Requirement: OpenBao Secrets Vault Service
The Docker Compose environment SHALL orchestrate an OpenBao container under `src/docker-compose/openbao/` with its dedicated `compose.yaml` and `bao.hcl` configuration exposing API port 8200 with persistent storage.

#### Scenario: OpenBao service availability
- **WHEN** the Compose environment is started
- **THEN** OpenBao SHALL accept API connections on host port 8200 and load storage/listener settings from `src/docker-compose/openbao/bao.hcl`.

### Requirement: Local Storage Volume Persistence
The Docker Compose configuration SHALL map all persistent service volumes strictly to subdirectories under the project's `./data/storage/` folder (`./data/storage/postgres`, `./data/storage/openbao`, `./data/storage/temporal`).

#### Scenario: Persistence across container restarts
- **WHEN** containers are stopped via `docker compose down` and restarted via `docker compose up -d`
- **THEN** all database records, vault state, and workflow histories stored under `./data/storage/` SHALL remain intact and available.

### Requirement: Environment Configuration Template
The Docker Compose environment SHALL maintain a centralized `.env.example` under `src/docker-compose/` declaring all port bindings and development credentials with safe defaults.

#### Scenario: Environment template inspection
- **WHEN** the project deployment assets are inspected
- **THEN** a `.env.example` file SHALL exist under `src/docker-compose/` without exposing production secrets.

### Requirement: Modular Compose Multi-File Aggregation
The Docker Compose architecture SHALL organize each non-custom infrastructure service in an isolated subfolder under `src/docker-compose/` and SHALL aggregate them into `src/docker-compose/compose.yaml` using Compose `include` syntax, linked by the root `compose.yaml`.

#### Scenario: Full infrastructure aggregation
- **WHEN** `docker compose config` is executed from the project root or `src/docker-compose/`
- **THEN** all modular services (postgres, temporal, temporal-ui, openbao, keycloak) SHALL resolve into a single unified container topology.

#### Scenario: Independent service debugging
- **WHEN** an operator runs `docker compose up -d` inside any service subfolder (such as `src/docker-compose/postgres/`)
- **THEN** that specific service SHALL be capable of starting independently on the shared network.

### Requirement: Root Lifecycle Scripts for Development Orchestration
The repository SHALL provide root-level POSIX-compliant shell scripts (`start.sh` and `stop.sh`) that coordinate local Docker infrastructure, database schema synchronization, FastAPI backend execution, and Vite frontend services for end-to-end local operation, with automatic self-bootstrapping and environment permission initialization on clean machines.

#### Scenario: One-click system startup via start.sh
- **WHEN** operator executes `./start.sh` from the repository root on a clean clone or migrated machine
- **THEN** the script verifies required tools (`docker`, `uv`, `node`/`npm`), ensures required storage and log directories (`data/storage/openbao`, `data/storage/postgres`, `data/logs`) exist with proper read/write permissions, automatically checks if `src/frontend/node_modules` is missing and runs `npm install` if needed, boots the PostgreSQL 16 container, waits until the database accepts TCP connections on port 5432, boots OpenBao and executes initial vault configuration, starts Temporal and Temporal UI, applies pending Alembic migrations, starts the FastAPI backend on port 8000, starts or verifies the Vite frontend server on port 5173, stores process PIDs in `.backend.pid` and `.frontend.pid`, and outputs an operational access banner with links.

#### Scenario: One-click system teardown via stop.sh
- **WHEN** operator executes `./stop.sh` from the repository root
- **THEN** the script terminates the background backend and frontend processes tracked by `.backend.pid` and `.frontend.pid` (or listening on ports 8000 and 5173), shuts down the PostgreSQL, OpenBao, and Temporal infrastructure containers, removes PID state files, and outputs a clean termination summary.
