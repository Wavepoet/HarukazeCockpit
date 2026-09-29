# Tasks

## 1. Core Rule Engine and Matcher Implementation

- [x] 1.1 Define evaluation models (`CompiledRule`, `RuleVerdict`, `VerdictAction`) and typed exceptions (`SecurityRuleError`, `SecurityBlockError`, `ApprovalRequiredError`) under `src/backend/app/rules/models.py`, verifying with unit tests for immutability and default attributes.
- [x] 1.2 Implement in-memory `RuleRegistry` under `src/backend/app/rules/registry.py` with platform/environment bucketing, pre-compiled regex caching, whitelist fast-pass, and strictness resolution (`BLOCK` > `REQUIRE_APPROVAL` > `ALLOW`), verifying sub-millisecond evaluation via unit tests.
- [x] 1.3 Implement `RuleEngine` under `src/backend/app/rules/engine.py` supporting permissive default mode, configurable strict mode, and multi-line code scanning, verifying with test cases covering both modes.

## 2. Web-First Dual-Mode Storage and Baseline Rules

- [x] 2.1 Implement YAML rule parser and serializer under `src/backend/app/rules/yaml_store.py` supporting file reading and writing, verifying roundtrip serialization tests.
- [x] 2.2 Implement `RuleSyncService` under `src/backend/app/rules/sync.py` providing cold-start "insert-only, never overwrite" seeding, atomic zero-downtime memory registry hot-swapping, and reverse export from PostgreSQL to YAML, verifying with database session integration tests.
- [x] 2.3 Populate baseline YAML rules for Linux servers (`rules/command/server_linux.yaml`) and network devices (`rules/command/network_devices.yaml`) blocking lethal commands while permitting daily operations, verifying file syntax validity.

## 3. Gateway Pre-Execution Interception Integration

- [x] 3.1 Hook `RuleEngine` into `DeviceAdapterGateway.execute_command` in `src/backend/app/adapters/gateway.py` to evaluate commands prior to adapter dispatch, raising `SecurityBlockError` on `BLOCK` and `ApprovalRequiredError` on `REQUIRE_APPROVAL`, verifying with mock-based gateway tests.
- [x] 3.2 Ensure authorized (`ALLOW`) and default permissive commands proceed normally through the gateway and record `matched_rule_id` in audit logging, verifying with end-to-end gateway execution tests.

## 4. Dry-Run Bench and Integration Documentation

- [x] 4.1 Implement offline `DryRunService` under `src/backend/app/rules/dry_run.py` calculating simulated verdicts and latency without target device communication, verifying with simulation test cases.
- [x] 4.2 Author `docs/markdown/服务架构与本地部署/Part-3-规则引擎与其他模块集成对接指南.md` detailing integration contracts for Gateway, Temporal (Part 4), Business API (Part 5), Web Cockpit HUD (Part 6), and audit logs, verifying document completeness.

## 5. Verification and Milestone Regression

- [x] 5.1 Execute full test suite via `uv run pytest tests/` and verify that all rule engine, adapter, database, and health check tests pass with 100% success.
- [x] 5.2 Execute linting and style checks via `uv run ruff check` and verify zero errors and zero warnings across the codebase.
