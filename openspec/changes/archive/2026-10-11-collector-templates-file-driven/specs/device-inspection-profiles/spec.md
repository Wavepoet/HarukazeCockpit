# Spec Delta

## MODIFIED Requirements

### Requirement: Customizable Inspection Command Profiles
The system SHALL provide file-driven inspection command templates stored as declarative YAML files in the top-level `collectors/` directory. Each template SHALL define an optional template identifier `name` (falling back to the file stem when omitted), target `platform`, description, and an ordered list of inspection commands. Each command SHALL define `command`, with optional `timeout_sec` (falling back to template-level or system default 30s), optional `is_critical` (defaulting to true), and optional `description`. The system SHALL discover templates on demand from disk without requiring application restarts, enabling instantaneous hot-reloading.

#### Scenario: Creating a custom inspection profile
- **WHEN** an operator adds or edits a YAML template file under `collectors/` (e.g., `collectors/cisco-bgp.yaml` with commands `show running-config` and `show ip bgp summary`)
- **THEN** the system SHALL parse the YAML file, apply default timeouts and criticality for unspecified command properties, register the template using its explicit `name` attribute (or file stem if `name` is omitted), and make it available immediately for device binding and execution without restarting services.

#### Scenario: Protection of built-in baseline profiles
- **WHEN** the system initializes or scans the `collectors/` directory
- **THEN** the baseline default templates (`cisco-default-inspection`, `huawei-default-inspection`, `linux-default-inspection`) SHALL be preserved and loaded from `collectors/`.

#### Scenario: Fallback resolution for template name and command defaults
- **WHEN** an operator creates a template file `collectors/my-switch.yaml` without top-level `name` and with commands specifying only the command string
- **THEN** the system SHALL assign `my-switch` as the template identifier, populate each command with the default `timeout_sec: 30` and `is_critical: true`, and successfully expose the template to the system.

### Requirement: Cockpit HUD Visual Configuration and Status Indication
The Cockpit HUD interface SHALL dynamically fetch available collector templates from the backend REST API, provide device drawer binding selectors defaulting to unconfigured, display an inline preview of commands associated with the selected template, and visually distinguish between collected and skipped snapshots during task execution.

#### Scenario: Device drawer selector defaults to unconfigured
- **WHEN** an operator opens the device connection configuration view or drawer in the Cockpit HUD
- **THEN** the interface SHALL retrieve the list of templates from `GET /api/v1/collectors`, render them in the collector template dropdown, display "[未配置 - 禁用状态采集]" as the default choice when unbound, and display the ordered command list and timeouts preview whenever a template is selected.

#### Scenario: Task monitor displays skipped status for unconfigured devices
- **WHEN** an operator views the execution timeline of a task running on a device without an assigned profile
- **THEN** the snapshot collection step SHALL display as muted/grayed out with label "[SKIPPED: 未配置采集命令集]" and allow the operator to inspect subsequent change execution steps.
