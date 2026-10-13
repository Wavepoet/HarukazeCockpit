# security-rule-engine Specification

## Purpose
Provides a deterministic, microsecond-latency security defense rule engine and connection authorization layer that inspects commands and scripts, manages in-memory rule indexing and Web-first dual storage synchronization, and enforces baseline safety guardrails for managed infrastructure.

## Requirements

### Requirement: In-Memory Fast Rule Evaluation and Strictness Resolution
The security rule engine SHALL maintain a compiled in-memory rule index segregated by asset category, platform, and environment scope, and SHALL evaluate commands in under 1 millisecond following strictness priority `BLOCK` > `REQUIRE_APPROVAL` > `ALLOW`.

#### Scenario: Critical block rule matches command
- **WHEN** a command matching a `BLOCK` rule pattern (e.g. `rm -rf /` or `mkfs`) is evaluated
- **THEN** the engine SHALL immediately return a verdict with action `BLOCK`, the matched rule ID, risk level `CRITICAL`, and the configured explanation reason.

#### Scenario: Sensitive command triggers approval requirement
- **WHEN** a command matches a `REQUIRE_APPROVAL` pattern (e.g. `reboot` or `shutdown`)
- **THEN** the engine SHALL return a verdict with action `REQUIRE_APPROVAL`, the matched rule ID, and approval guidance reason.

#### Scenario: Read-only whitelist fast-pass
- **WHEN** a recognized read-only inspection command (such as `show *`, `display *`, `uptime`, or `cat /proc/cpuinfo`) is evaluated
- **THEN** the engine SHALL fast-pass the command with action `ALLOW` without scanning subsequent destructive patterns.

#### Scenario: Multi-rule conflict resolution
- **WHEN** a command matches multiple rules with differing actions
- **THEN** the engine SHALL resolve the conflict by selecting the most restrictive verdict (`BLOCK` over `REQUIRE_APPROVAL`, and `REQUIRE_APPROVAL` over `ALLOW`).

### Requirement: Default Permissive Mode and Configurable Strict Mode
The security rule engine SHALL default to permissive mode where unmatched commands evaluate to `ALLOW`, and SHALL support a configurable strict mode where unmatched non-whitelisted commands on targeted platforms evaluate to `REQUIRE_APPROVAL`.

#### Scenario: Permissive mode default execution
- **WHEN** an uncataloged non-destructive command (such as `systemctl status nginx`) is evaluated under default permissive mode
- **THEN** the engine SHALL return an `ALLOW` verdict with empty matched rule metadata.

#### Scenario: Strict mode execution
- **WHEN** an uncataloged command is evaluated under strict mode
- **THEN** the engine SHALL return a `REQUIRE_APPROVAL` verdict mandating administrative review.

### Requirement: Web-First Dual-Mode Storage and Synchronization
The system SHALL treat the PostgreSQL database table `security_rules` as the live runtime authority (Live Authority), use disk YAML files (`rules/**/*.yaml`) as initial seeds, and enforce an "insert-only, never overwrite" policy during cold-start synchronization to protect Web-configured settings.

#### Scenario: Cold-start seed loading
- **WHEN** the engine initializes against a database missing pre-seeded YAML rules
- **THEN** the system SHALL insert the missing rules into `security_rules` and leave any existing database rules unchanged.

#### Scenario: Web update hot-swap
- **WHEN** a rule is updated, created, or disabled via the Web interface
- **THEN** the engine SHALL persist the change in PostgreSQL and atomically swap the in-memory compiled index without blocking in-flight command evaluations.

#### Scenario: Exporting database rules to YAML
- **WHEN** an administrative export command or synchronization routine is executed
- **THEN** the system SHALL serialize all active database rules into properly formatted YAML files under `rules/command/` and `rules/code/` for GitOps tracking.

### Requirement: Pre-Seeded Permissive Baseline Security Rules
The system SHALL provide out-of-the-box permissive baseline YAML rule sets for Linux servers and network devices that block catastrophic destruction while allowing common operational tasks.

#### Scenario: Linux baseline lethal command prevention
- **WHEN** evaluating commands against Linux servers
- **THEN** the engine SHALL enforce baseline rules blocking root filesystem deletion (`rm -rf /`), raw disk formatting (`mkfs`), and direct disk block writing (`dd of=/dev/sd*`), while flagging reboot/shutdown for approval.

#### Scenario: Network device configuration protection
- **WHEN** evaluating commands against network devices
- **THEN** the engine SHALL enforce baseline rules blocking startup configuration erasure (`erase startup-config`, `write erase`) and flash storage formatting (`format flash:`), while flagging interface shutdown and reload for approval.

### Requirement: Offline Rule Dry-Run Bench and Simulation
The security rule engine SHALL expose an offline simulation evaluation interface (Dry-Run Bench) that accepts sample command lines, target asset metadata, and optional draft rule definitions, returning full evaluation traces without dispatching to any device.

#### Scenario: Simulating command evaluation
- **WHEN** a user or client submits a command string with candidate platform metadata to the dry-run endpoint
- **THEN** the engine SHALL return the simulated verdict action, matched rule identifier, regular expression pattern, and evaluation latency in microseconds.

### Requirement: Rule Groups Aggregation and Hierarchical Evaluation
The security rule engine SHALL support grouping rules into named rule groups (`RuleGroup`), persisting custom rule groups in database storage, associating rule groups to target devices, and evaluating commands against device-specific extra rules and assigned rule groups with priority: `Device Extra Rules` > `Device Assigned Rule Groups` > `Global Baseline Rules`. The engine SHALL provide 8 fine-grained built-in domain rule groups (`container_ops`, `server_network_defense`, `system_power_storage`, `linux_readonly_diagnostic`, `routing_protocol_defense`, `interface_link_defense`, `network_system_config`, `network_readonly_telemetry`) along with backward-compatible aggregate baseline aliases (`linux_baseline`, `network_baseline`, `lethal_defense`, `readonly_inspection`). Built-in rule groups SHALL feature concise naming and be protected from deletion, while custom rule groups SHALL support dynamic creation and deletion, with deletion automatically unbinding the group from associated devices.

#### Scenario: Device extra rule overrides group rule
- **WHEN** a command is evaluated on a device that has a device-specific extra rule with action `BLOCK` for `systemctl restart nginx`, while the device's assigned rule group allows it
- **THEN** the engine SHALL prioritize the device extra rule and return a `BLOCK` verdict.

#### Scenario: Evaluating command across assigned rule groups
- **WHEN** a command is evaluated on a device associated with multiple rule groups (e.g. Linux 基线 and 高危拦截, or fine-grained container_ops and system_power_storage)
- **THEN** the engine SHALL aggregate rules across all assigned groups and resolve conflicts according to strictness priority (`BLOCK` > `REQUIRE_APPROVAL` > `ALLOW`).

#### Scenario: Built-in default rule groups availability and protection
- **WHEN** the engine initializes or an operator inspects default rule groups
- **THEN** it SHALL provide 8 fine-grained built-in rule groups (`容器治理`, `主机网络防线`, `系统底层防线`, `主机只读诊断`, `核心路由协议保护`, `核心接口防护`, `网络系统红线`, `网络全息遥测`) alongside aggregate baseline aliases, and reject deletion attempts against built-in groups with a 400 Bad Request error.

#### Scenario: Creating a custom rule group
- **WHEN** an operator submits a `POST /api/v1/rules/groups` request containing a group ID, name, description, target category, and rule ID list
- **THEN** the system SHALL persist the custom rule group with `is_builtin = False` and make it immediately available for device assignment and evaluation.

#### Scenario: Deleting a custom rule group with automatic unbind
- **WHEN** an operator submits a `DELETE /api/v1/rules/groups/{id}` request for a custom rule group
- **THEN** the system SHALL delete the rule group entity and automatically strip the group ID from all devices' assigned rule groups metadata.

