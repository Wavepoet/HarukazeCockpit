# Spec Delta

## MODIFIED Requirements

### Requirement: Standardized Directory Scaffolding
The repository SHALL establish distinct root-level directories for documentation (`docs/`), policy rules (`rules/`), persistent data (`data/`), source code and infrastructure workspace (`src/` containing `backend/`, `frontend/`, and `docker-compose/`), and automated tests (`tests/`).

#### Scenario: Full scaffolding presence
- **WHEN** the project structure is inspected
- **THEN** directories `docs/`, `rules/`, `data/`, `src/`, and `tests/` SHALL all exist in the project root, and `src/` SHALL contain subdirectories `backend/`, `frontend/`, and `docker-compose/`.
