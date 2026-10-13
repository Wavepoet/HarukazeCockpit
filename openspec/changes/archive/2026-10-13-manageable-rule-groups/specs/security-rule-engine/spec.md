# Spec Delta: security-rule-engine

## MODIFIED Requirements

### Requirement: Rule Groups Aggregation and Hierarchical Evaluation
The security rule engine SHALL support grouping rules into named rule groups (`RuleGroup`), persisting custom rule groups in database storage, associating rule groups to target devices, and evaluating commands against device-specific extra rules and assigned rule groups with priority: `Device Extra Rules` > `Device Assigned Rule Groups` > `Global Baseline Rules`. Built-in rule groups SHALL feature concise naming, while custom rule groups SHALL support dynamic creation and deletion, with deletion automatically unbinding the group from associated devices.

#### Scenario: Device extra rule overrides group rule
- **WHEN** a command is evaluated on a device that has a device-specific extra rule with action `BLOCK` for `systemctl restart nginx`, while the device's assigned rule group allows it
- **THEN** the engine SHALL prioritize the device extra rule and return a `BLOCK` verdict.

#### Scenario: Evaluating command across assigned rule groups
- **WHEN** a command is evaluated on a device associated with multiple rule groups (e.g. Linux 基线 and 高危拦截)
- **THEN** the engine SHALL aggregate rules across all assigned groups and resolve conflicts according to strictness priority (`BLOCK` > `REQUIRE_APPROVAL` > `ALLOW`).

#### Scenario: Built-in default rule groups availability and protection
- **WHEN** the engine initializes or an operator inspects default rule groups
- **THEN** it SHALL provide 4 out-of-the-box built-in rule groups with concise names: `Linux 基线` (`linux_baseline`), `网络基线` (`network_baseline`), `高危拦截` (`lethal_defense`), and `只读巡检` (`readonly_inspection`), and reject deletion attempts against built-in groups with a 400 Bad Request error.

#### Scenario: Creating a custom rule group
- **WHEN** an operator submits a `POST /api/v1/rules/groups` request containing a group ID, name, description, target category, and rule ID list
- **THEN** the system SHALL persist the custom rule group with `is_builtin = False` and make it immediately available for device assignment and evaluation.

#### Scenario: Deleting a custom rule group with automatic unbind
- **WHEN** an operator submits a `DELETE /api/v1/rules/groups/{id}` request for a custom rule group
- **THEN** the system SHALL delete the rule group entity and automatically strip the group ID from all devices' assigned rule groups metadata.
