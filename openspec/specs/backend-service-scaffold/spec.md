# backend-service-scaffold Specification

## Purpose

Defines the Python backend service foundation for HarukazeCockpit, specifying package and dependency management with uv, PEP 621 metadata, modular application architecture, FastAPI entrypoint, and automated test integration.

## Requirements

### Requirement: Package and Dependency Management with uv
The backend service workspace under `src/backend/` SHALL be managed using `uv`, declaring its build configuration and dependencies in a PEP 621 compliant `pyproject.toml`, pinning Python runtime to 3.12 via `.python-version`, and generating a reproducible `uv.lock` file.

#### Scenario: Dependency installation and synchronization
- **WHEN** `uv sync` is executed within `src/backend/`
- **THEN** it SHALL resolve and install all declared runtime and development dependencies into a local isolated `.venv/` matching `uv.lock`.

### Requirement: Layered Application Architecture Scaffolding
The backend service SHALL structure its application package under `src/backend/app/` with designated module boundaries for configuration (`core/`), API controllers (`api/`), database connections (`db/`), data models (`models/`), business services (`services/`), workflow workers (`workers/`), and device adapters (`adapters/`).

#### Scenario: Architectural module presence
- **WHEN** the backend source package is inspected
- **THEN** directories `app/core/`, `app/api/`, `app/db/`, `app/models/`, `app/services/`, `app/workers/`, and `app/adapters/` SHALL all exist with package `__init__.py` markers.

### Requirement: FastAPI Application Factory and Health Probe
The backend service SHALL provide an asynchronous FastAPI application entrypoint in `src/backend/app/main.py` that exposes a health check endpoint at `GET /api/v1/health` returning system status, service name, and version.

#### Scenario: Successful health probe response
- **WHEN** an HTTP GET request is sent to `/api/v1/health`
- **THEN** the server SHALL respond with HTTP status 200 and a JSON payload containing `"status": "ok"` along with service metadata.

### Requirement: Automated Testing Integration
The repository SHALL establish automated test coverage under `tests/` validating backend application instantiation and endpoint availability, executable via `uv run pytest`.

#### Scenario: Running test suite
- **WHEN** an operator runs `uv run pytest tests/` from `src/backend/`
- **THEN** all backend unit and API integration tests SHALL execute and pass.
