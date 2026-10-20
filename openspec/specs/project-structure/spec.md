# project-structure Specification

## Purpose

Defines the standardized directory scaffolding and asset organization for HarukazeCockpit, establishing isolated spaces for documentation, policy rules, persistent data, and source modules.

## Requirements

### Requirement: Standardized Directory Scaffolding
The repository SHALL establish distinct root-level directories for documentation (`docs/`), policy rules (`rules/`), persistent data (`data/`), source code and infrastructure workspace (`src/` containing `backend/`, `frontend/`, and `docker-compose/`), and automated tests (`tests/`).

#### Scenario: Full scaffolding presence
- **WHEN** the project structure is inspected
- **THEN** directories `docs/`, `rules/`, `data/`, `src/`, and `tests/` SHALL all exist in the project root, and `src/` SHALL contain subdirectories `backend/`, `frontend/`, and `docker-compose/`.

### Requirement: Document and Diagram Consolidation
The repository SHALL organize architectural Draw.io files (`.dio`) into `docs/diagrams/` and relocate architecture documentation into `docs/markdown/` while strictly preserving document contents and file structures.

#### Scenario: Relocation of Drawio diagrams
- **WHEN** diagram assets are organized
- **THEN** all `.dio` files SHALL be moved to `docs/diagrams/` and no `.dio` files SHALL remain directly in the project root.

#### Scenario: Relocation of Markdown design documentation
- **WHEN** markdown design documentation is reorganized
- **THEN** all files and subdirectories under `markdown/` SHALL reside under `docs/markdown/` with zero textual content changes.

### Requirement: Data Persistence and Snapshot Isolation
The repository SHALL maintain dedicated subdirectories under `data/` for pre-change configuration snapshots (`data/snapshots/`), inspection reports (`data/reports/`), raw execution logs (`data/logs/`), and local container storage mounts (`data/storage/`).

#### Scenario: Data hierarchy initialization
- **WHEN** the data directory is scaffolded
- **THEN** `data/snapshots/`, `data/reports/`, `data/logs/`, and `data/storage/` SHALL exist with `.gitkeep` files ensuring directory retention in version control.

### Requirement: Root Navigation Link Validity
The project root `README.md` SHALL maintain accurate and working relative links referencing relocated documentation in `docs/markdown/` and diagram assets in `docs/diagrams/`.

#### Scenario: Document link verification
- **WHEN** hyperlinks in root `README.md` are resolved
- **THEN** all documentation and diagram references SHALL successfully target existing files under `docs/`.
