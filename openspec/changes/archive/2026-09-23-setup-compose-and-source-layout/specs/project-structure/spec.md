# Spec Delta

## MODIFIED Requirements

### Requirement: Standardized Directory Scaffolding
The repository SHALL establish distinct root-level directories for documentation (`docs/`), policy rules (`rules/`), persistent data (`data/`), deployment definitions (`deploy/`), source code workspace (`src/` containing `backend/` and `frontend/`), and automated tests (`tests/`).

#### Scenario: Full scaffolding presence
- **WHEN** the project structure is inspected
- **THEN** directories `docs/`, `rules/`, `data/`, `deploy/`, `src/`, and `tests/` SHALL all exist in the project root.
