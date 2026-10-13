# Spec Delta: web-cockpit-frontend

## MODIFIED Requirements

### Requirement: Agent Permission and Device Authorization Matrix
The system SHALL provide an Agent Permissions and Execution Governance workspace (`AgentPermissionsView`) incorporating:
1. Agent identity definitions (Network Agent, Host Agent) and operational scopes;
2. An interactive Rule Group Selector module that displays the currently selected rule group, and upon click expands a menu of available built-in groups (`Linux 基线`, `网络基线`, `高危拦截`, `只读巡检`) and user-created custom rule groups with active rule counts and delete actions, terminating with a `+ 创建安全规则组` (Create Rule Group) navigation trigger;
3. A focused Rule Group Inspector displaying the selected group's metadata, deletion controls (for custom groups), and rule list with live toggles;
4. A dedicated Create Rule Group view accessible via the bottom selector action, supporting group name, ID, platform category, description, and multi-select rule association, with back navigation to the group inspector;
5. A Device Rule Governance table displaying all managed devices, enabling operators to assign one or more rule groups to devices via multi-select tags, and configure device-specific extra rules.

#### Scenario: Inspecting agent device privilege
- **WHEN** an operator accesses the Agent Permissions workspace
- **THEN** the interface displays Agent identity definitions, the Rule Group Selector module defaulting to the first rule group, and the Device Rule Governance table.

#### Scenario: Switching active rule group via selector dropdown
- **WHEN** an operator clicks the Rule Group Selector module and selects a different rule group from the dropdown list
- **THEN** the view updates to focus on the selected rule group and renders its specific assigned rules and metadata.

#### Scenario: Navigating to create rule group view
- **WHEN** an operator opens the Rule Group Selector module and clicks the `+ 创建安全规则组` item at the bottom of the list
- **THEN** the workspace transitions to the dedicated Create Rule Group view with form fields for group details and a multi-select rule checklist, along with a back navigation button.

#### Scenario: Deleting a custom rule group from UI
- **WHEN** an operator triggers deletion on a custom rule group and confirms the prompt
- **THEN** the system calls `DELETE /api/v1/rules/groups/{id}`, removes the group from the list, switches focus to a default group, and refreshes device assignments.

#### Scenario: Assigning rule groups to a device
- **WHEN** an operator selects or deselects rule groups for a device in the Device Rule Governance table
- **THEN** the system updates the device's assigned rule groups and persists the configuration to the backend database.

#### Scenario: Adding device-specific extra rules
- **WHEN** an operator configures an extra rule on a specific device and saves changes
- **THEN** the system persists the private rule in the device's metadata, ensuring it takes precedence over inherited rule groups during command evaluation on that device.
