# Tasks

## 1. Directory Structure and Default YAML Templates

- [x] 1.1 Create top-level `collectors/` directory and pre-seed baseline template `collectors/cisco-default.yaml` with explicit name `cisco-default-inspection`, verifying file parses validly with PyYAML.
- [x] 1.2 Pre-seed `collectors/huawei-default.yaml` (`name: huawei-default-inspection`) and `collectors/linux-default.yaml` (`name: linux-default-inspection`), verifying file syntax and command contents match baseline defaults.

## 2. Backend Schemas and CollectorTemplateManager Service

- [x] 2.1 Define Pydantic schemas in `src/backend/app/schemas/collector.py` for command items, template summaries, and full template responses, verifying schema validation with unit tests.
- [x] 2.2 Implement `CollectorTemplateManager` in `src/backend/app/services/snapshot/template_manager.py` with on-demand directory scanning, fallback name resolution (name key or filename stem), default timeouts (30s), criticality defaults (true), and error handling for malformed YAML, verifying with pytest.
- [x] 2.3 Refactor `SnapshotCollector` in `src/backend/app/services/snapshot/collector.py` to resolve inspection commands via `CollectorTemplateManager`, preserving the strict skip-on-blank rule, verifying existing snapshot tests pass.

## 3. Backend REST API Endpoints

- [x] 3.1 Implement API router `src/backend/app/api/v1/collectors.py` exposing `GET /api/v1/collectors` and `GET /api/v1/collectors/{name}`, returning 404 for missing templates, verifying with FastAPI test client.
- [x] 3.2 Register the collectors router in `src/backend/app/api/v1/router.py`, verifying endpoints appear in OpenAPI schema and respond to HTTP requests.

## 4. Frontend Cockpit Integration

- [x] 4.1 Update frontend API client `src/frontend/src/api/client.ts` with `getCollectorTemplates` and `getCollectorTemplateDetail` methods, verifying TypeScript compiles cleanly.
- [x] 4.2 Upgrade `src/frontend/src/views/ConnectionConfigView.vue` to dynamically fetch available templates on mount, render options with "[未配置 - 禁用状态采集]" fallback, and display an inline monospace command preview card with timeouts and criticality badges, verifying UI rendering and state reactivity.

## 5. End-to-End Verification

- [x] 5.1 Add an automated integration test verifying dynamic hot-reloading: creating a temporary YAML template file in `collectors/`, asserting immediate availability via `GET /api/v1/collectors`, and verifying cleanup.
- [x] 5.2 Execute backend test suite (`pytest`) and frontend linting/type checks to verify overall system health.
