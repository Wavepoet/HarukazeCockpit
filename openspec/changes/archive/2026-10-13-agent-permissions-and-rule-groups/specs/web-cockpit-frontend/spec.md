# Spec Delta: web-cockpit-frontend

## MODIFIED Requirements

### Requirement: Agent Permission and Device Authorization Matrix
The system SHALL provide an Agent Permissions and Execution Governance workspace (`AgentPermissionsView`) incorporating:
1. Agent identity definitions (Network Agent, Host Agent) and operational scopes;
2. A centralized Rule Groups Management interface allowing operators to view built-in rule groups (Linux Baseline, Network Baseline, High-Risk Lethal Defense, Read-Only Inspection Pass), create custom rule groups, author custom execution rules with pattern matching (regex or wildcard) and verdict actions (`ALLOW`, `REQUIRE_APPROVAL`, `BLOCK`), and toggle rule states with live backend persistence;
3. A Device Rule Governance table displaying all managed devices, enabling operators to assign one or more rule groups to devices via multi-select tags, and configure device-specific extra rules (custom private overrides).

#### Scenario: Inspecting agent device privilege
- **WHEN** an operator accesses the Agent Permissions workspace
- **THEN** the interface displays Agent identity definitions, available Rule Groups with active rule counts, and the Device Rule Governance table.

#### Scenario: Creating a custom execution rule
- **WHEN** an operator opens the "Add Custom Rule" modal, specifies a rule name, pattern, action (`BLOCK`, `REQUIRE_APPROVAL`, or `ALLOW`), target category, and risk level, and submits the form
- **THEN** the system persists the rule via `POST /api/v1/rules`, hot-reloads the rule engine, and updates the rule list immediately.

#### Scenario: Assigning rule groups to a device
- **WHEN** an operator selects or deselects rule groups for a device in the Device Rule Governance table
- **THEN** the system updates the device's assigned rule groups and persists the configuration to the backend database.

#### Scenario: Adding device-specific extra rules
- **WHEN** an operator configures an extra rule on a specific device and saves changes
- **THEN** the system persists the private rule in the device's metadata, ensuring it takes precedence over inherited rule groups during command evaluation on that device.
