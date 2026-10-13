# Spec Delta: security-rule-engine

## ADDED Requirements

### Requirement: Rule Groups Aggregation and Hierarchical Evaluation
The security rule engine SHALL support grouping rules into named rule groups (`RuleGroup`), associating rule groups to target devices, and evaluating commands against device-specific extra rules and assigned rule groups with priority: `Device Extra Rules` > `Device Assigned Rule Groups` > `Global Baseline Rules`.

#### Scenario: Device extra rule overrides group rule
- **WHEN** a command is evaluated on a device that has a device-specific extra rule with action `BLOCK` for `systemctl restart nginx`, while the device's assigned rule group allows it
- **THEN** the engine SHALL prioritize the device extra rule and return a `BLOCK` verdict.

#### Scenario: Evaluating command across assigned rule groups
- **WHEN** a command is evaluated on a device associated with multiple rule groups (e.g. Linux Baseline and Lethal Defense)
- **THEN** the engine SHALL aggregate rules across all assigned groups and resolve conflicts according to strictness priority (`BLOCK` > `REQUIRE_APPROVAL` > `ALLOW`).

#### Scenario: Built-in default rule groups availability
- **WHEN** the engine initializes
- **THEN** it SHALL provide 4 out-of-the-box built-in rule groups: Linux Server Baseline Group, Network Equipment Baseline Group, High-Risk Lethal Defense Group, and Read-Only Inspection Pass Group.
