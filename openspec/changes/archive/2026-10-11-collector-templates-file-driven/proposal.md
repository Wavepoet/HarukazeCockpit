# Proposal

## Why

Currently, device state inspection and snapshot commands are hardcoded in backend Python code (`defaults.py`), leaving operators unable to view, customize, or add collection commands without modifying source code. Migrating to a file-driven (Configuration-as-Code) template system under a top-level `collectors/` directory allows SRE and network engineers to create and edit YAML templates directly with instant hot-reloading, while empowering the Cockpit frontend to dynamically render available templates with live command previews.

## What Changes

- **File-Driven Collector Directory**: Establish a top-level `collectors/` directory storing declarative YAML templates (pre-seeding `cisco-default.yaml`, `huawei-default.yaml`, and `linux-default.yaml`) with GitOps tracking.
- **Dynamic Hot-Reloading & Validation**: Implement a stateless/on-demand template manager that parses YAML files, applies sensible defaults for timeouts and criticality, and infers template names from file stems when omitted.
- **RESTful Inspection Template APIs**: Expose `GET /api/v1/collectors` and `GET /api/v1/collectors/{name}` returning discovered templates, metadata, and ordered command definitions.
- **Snapshot Execution Decoupling**: Update `SnapshotCollector` to resolve commands dynamically from disk templates based on device bindings (`collector_template`), preserving the strict skip-on-blank rule.
- **Cockpit Frontend Integration**: Upgrade `ConnectionConfigView.vue` to dynamically fetch available templates for device binding and provide an instant inline command preview block.

## Capabilities

### New Capabilities
- None (builds upon existing inspection and API capabilities).

### Modified Capabilities
- `device-inspection-profiles`: Update profile storage from code/DB to disk-based declarative YAML templates in `collectors/`, support dynamic discovery and hot-reloading, and update frontend binding with live command preview.
- `api-and-credential-service`: Introduce REST endpoints under `/api/v1/collectors` for querying discovered collector inspection profiles and commands.

## Impact

- **Backend Modules**:
  - `src/backend/app/services/snapshot/template_manager.py` (new service)
  - `src/backend/app/services/snapshot/collector.py` (update profile resolution)
  - `src/backend/app/schemas/collector.py` (new schemas)
  - `src/backend/app/api/v1/collectors.py` (new router)
  - `src/backend/app/api/v1/router.py` (mount collectors router)
- **Filesystem**:
  - `collectors/` directory with `cisco-default.yaml`, `huawei-default.yaml`, `linux-default.yaml`
- **Frontend Modules**:
  - `src/frontend/src/api/client.ts` (add `getCollectorTemplates`)
  - `src/frontend/src/views/ConnectionConfigView.vue` (dynamic dropdown & command preview card)
- **Breaking Changes**: None. Existing device bindings matching default names (`cisco-default-inspection`, etc.) remain fully compatible.
