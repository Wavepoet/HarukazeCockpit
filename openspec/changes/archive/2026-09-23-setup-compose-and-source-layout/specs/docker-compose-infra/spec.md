# Spec Delta

## Purpose

Defines the local container infrastructure orchestration for hzrukazeCockpit using Docker Compose, providing multi-database persistence, workflow engine, secrets vault, and identity services.

## ADDED Requirements

### Requirement: Multi-Database PostgreSQL Service
The Docker Compose environment SHALL orchestrate a PostgreSQL 16 database service that automatically executes an initialization script on first launch to provision isolated databases (`hzrukaze_core`, `temporal`, `temporal_visibility`, `keycloak`) with dedicated credentials.

#### Scenario: First-run database initialization
- **WHEN** the PostgreSQL container starts with an empty data volume
- **THEN** it SHALL execute the initialization script and create `hzrukaze_core`, `temporal`, `temporal_visibility`, and `keycloak` databases with configured user access.

### Requirement: Temporal Workflow Engine and Web UI Orchestration
The Docker Compose environment SHALL orchestrate Temporal Server connected to the PostgreSQL persistence backend and Temporal Web UI mapped to host port 8088 to avoid port collision with standard web services.

#### Scenario: Temporal service availability
- **WHEN** the Compose environment is started with `docker compose up -d`
- **THEN** Temporal Server gRPC interface SHALL listen on port 7233 and Temporal Web UI SHALL be accessible on port 8088.

### Requirement: OpenBao Secrets Vault Service
The Docker Compose environment SHALL orchestrate an OpenBao container exposing API port 8200 with persistent file or Raft storage.

#### Scenario: OpenBao service availability
- **WHEN** the Compose environment is started
- **THEN** OpenBao SHALL accept API connections on host port 8200 and persist its vault state under the designated data volume.

### Requirement: Local Storage Volume Persistence
The Docker Compose configuration SHALL map all persistent service volumes strictly to subdirectories under the project's `./data/storage/` folder (`./data/storage/postgres`, `./data/storage/openbao`, `./data/storage/temporal`).

#### Scenario: Persistence across container restarts
- **WHEN** containers are stopped via `docker compose down` and restarted via `docker compose up -d`
- **THEN** all database records, vault state, and workflow histories stored under `./data/storage/` SHALL remain intact and available.

### Requirement: Environment Configuration Template
The Docker Compose environment SHALL utilize environment variables for all ports, credentials, and host bindings, and SHALL provide a `.env.example` template containing safe development defaults.

#### Scenario: Environment template inspection
- **WHEN** the project deployment assets are inspected
- **THEN** a `.env.example` file SHALL exist declaring all required variables without exposing production secrets.
