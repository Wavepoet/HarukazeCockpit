# Spec Delta

## MODIFIED Requirements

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
