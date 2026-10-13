# Proposal: Agent Permissions & Rule Groups Governance

## Why

Currently, the Agent Permissions Center (`AgentPermissionsView.vue`) offers only static, in-memory role dropdowns (`FULL_CONFIG`, `READ_ONLY`, `FORBIDDEN`) per device that do not persist to the database or enforce runtime interception. Meanwhile, while the backend Rule Engine provides powerful pattern matching and actions (`ALLOW`, `REQUIRE_APPROVAL`, `BLOCK`), users cannot define custom rules from the UI or organize rules into reusable "Rule Groups" (e.g., Linux Baseline, Network Baseline, High-Risk Lethal Defense, Read-Only Inspection). 

This change upgrades the Agent Permissions & Governance center to support centralized Rule Groups, user-defined custom rules, device-level rule group assignments, and device-specific extra rules, establishing true zero-trust command authorization for SRE Agents.

## What Changes

- **Rule Groups Architecture**: Introduce 4 out-of-the-box built-in rule groups (`Linux Server Baseline Group`, `Network Equipment Baseline Group`, `High-Risk Lethal Defense Group`, `Read-Only Inspection Pass Group`) alongside support for user-created custom rule groups.
- **Custom Rule Creation & Management**: Allow users to author, toggle, edit, and delete custom execution rules via an interactive modal with pattern templates (regex/wildcard) and verdict actions (`ALLOW`, `REQUIRE_APPROVAL`, `BLOCK`), hot-reloading the in-memory engine.
- **Device-Level Rule Assignment & Extra Rules**: Enable operators to bind one or multiple rule groups to any managed device, and configure device-specific extra rules (private overrides) stored in `device_assets.extra_metadata`.
- **Runtime Hierarchical Interception**: Update `DryRunService` and `AgentToolDispatcher` to evaluate commands along the priority chain: `Device-Specific Extra Rules` -> `Device Bound Rule Groups` -> `Global Baseline Rules` -> `Default Permissive Fallback`.
- **UI/UX Modernization for AgentPermissionsView**: Redesign `AgentPermissionsView.vue` with tabbed/card views for Rule Groups Governance, Device Rule Assignment & Overrides, and an Interactive Rule Dry-Run Sandbox.

## Capabilities

### Modified Capabilities
- `security-rule-engine`: Update requirements to support rule group aggregation, device-level rule group assignment resolution, and device-specific extra rules evaluation during dry-run and tool execution.
- `web-cockpit-frontend`: Update `AgentPermissionsView` requirements to provide full rule groups management, custom rule creation modal, device-to-group binding, device-specific custom rules drawer, and live simulation testing with database persistence.

## Impact

- **Backend**:
  - `src/backend/app/rules/` (`models.py`, `registry.py`, `dry_run.py`, `engine.py`): Support group tags/associations and device extra rules in evaluation pipeline.
  - `src/backend/app/api/v1/rules.py` & `devices.py`: Support rule group queries and updating device-level rule groups/extra rules.
  - `src/backend/app/services/agent/tools.py`: Pass device context to rule evaluation during `execute_diagnostic_cmd` and `create_change_ticket`.
- **Frontend**:
  - `src/frontend/src/views/AgentPermissionsView.vue`: Complete revamp into a modern Agent Permissions & Execution Governance center.
  - `src/frontend/src/stores/ruleStore.ts` & `deviceStore.ts`: Add rule creation/deletion/group binding actions.
  - `src/frontend/src/i18n/index.ts`: Add bilingual localization keys for rule groups, actions, and form modals.
