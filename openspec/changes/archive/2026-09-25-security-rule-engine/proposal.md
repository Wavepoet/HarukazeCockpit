# Proposal

## Why

External Large Language Models (LLMs) cannot be trusted to strictly obey prompt-based safety constraints. To prevent catastrophic commands (e.g., recursive root deletions, disk formatting, or startup configuration wipes) and coordinate human-in-the-loop approvals for sensitive infrastructure changes, HarukazeCockpit requires an AI-native bastion host rule engine (Part 3). This engine provides deterministic, microsecond-latency interception before any command reaches target Linux servers or network devices.

## What Changes

- **In-Memory Rule Matching Engine (`RuleEngine` / `RuleRegistry`)**:
  - Implements bucketing by asset category, platform, and environment scope to minimize rule evaluation overhead (< 1ms).
  - Whitelist fast-pass for safe read-only commands (e.g., `show *`, `cat /proc/*`).
  - Strictness resolution order: `BLOCK` > `REQUIRE_APPROVAL` > `ALLOW`.
  - Default permissive mode (unmatched commands execute with standard audit) with configurable strict-mode toggle.
- **Web-First Dual-Mode Storage & Synchronization**:
  - Establishes PostgreSQL (`security_rules`) as the live runtime authority (Live Authority).
  - Uses `rules/**/*.yaml` as initial seeds and GitOps export targets.
  - Bootstrap synchronization follows "insert-only, never overwrite" to protect Web-configured settings.
  - Atomic zero-downtime hot-swap for memory registries upon database updates or file sync triggers.
- **Pre-Seeded Permissive Baseline Rules**:
  - Ships default permissive baseline rules for Linux (`rules/command/server_linux.yaml`) and network equipment (`rules/command/network_devices.yaml`).
  - Blocks lethal operations while allowing daily operational commands.
- **Device Adapter Gateway Pre-Execution Interception**:
  - Integrates pre-execution rule evaluation into `DeviceAdapterGateway.execute_command`.
  - Raises `SecurityBlockError` on `BLOCK` and `ApprovalRequiredError` on `REQUIRE_APPROVAL`.
- **Integration Specification Documentation**:
  - Authors a comprehensive integration guide in `docs/markdown/服务架构与本地部署/Part-3-规则引擎与其他模块集成对接指南.md` covering contracts with Gateway, Temporal (Part 4), Business API (Part 5), Web Cockpit HUD (Part 6), and audit logs.

## Capabilities

### New Capabilities
- `security-rule-engine`: Core in-memory rule matcher, multi-line code and regex command evaluation, Web-first dual storage synchronization, dry-run simulation, and baseline rule definitions.

### Modified Capabilities
- `device-adapters-and-protocols`: Enhances `DeviceAdapterGateway` execution lifecycle with mandatory pre-dispatch security evaluation and interception error handling.

## Impact

- **Backend Architecture**: Introduces rule registry, evaluation services, and sync utilities under `src/backend/app/services/` or `src/backend/app/rules/`.
- **Gateway Integration**: Updates `src/backend/app/adapters/gateway.py` to evaluate commands prior to adapter execution.
- **Storage & Disk Files**: Populates `rules/command/` and `rules/code/` with structured YAML rule definitions.
- **Documentation**: Adds dedicated Part 3 integration guide in `docs/markdown/服务架构与本地部署/`.
- **Testing**: Adds automated test suites verifying microsecond matcher performance, dual-mode sync conflict resolution, and gateway interception behavior.
