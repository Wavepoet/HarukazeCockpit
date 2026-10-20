# Proposal: Manageable Security Rule Groups and Focused WebUI Selection

## Why

Currently, security rule groups in HarukazeCockpit are statically hardcoded with verbose names (e.g., "Linux 服务器基础基线安全组", "高危破坏性操作零容忍防御组") and displayed in a flat grid of cards across the top of the permissions page. Operators cannot dynamically create or delete custom rule groups, cannot inspect group rules in a focused selector workflow, and lack a dedicated creation view with straightforward rule association.

This change transforms security rule groups into fully manageable entities (built-in templates + user-created custom groups), simplifies default group names, and revamps the WebUI to feature an interactive group selector dropdown/module with a bottom link to a dedicated group creation view.

## What Changes

1. **Succinct Built-in Rule Group Names**:
   - Shorten default built-in group names to clear, concise labels:
     - `Linux 基线` (`linux_baseline`)
     - `网络基线` (`network_baseline`)
     - `高危拦截` (`lethal_defense`)
     - `只读巡检` (`readonly_inspection`)
2. **Dynamic Rule Group Lifecycle & Persistence (CRUD)**:
   - Provide database persistence for security rule groups (`SecurityRuleGroup` entity).
   - Support `POST /api/v1/rules/groups` to create custom groups and `DELETE /api/v1/rules/groups/{id}` to remove custom groups.
   - Built-in groups are protected against deletion.
   - Deleting a custom rule group automatically unbinds its ID from any devices that have it assigned (`extra_metadata.rule_groups`).
3. **WebUI Rule Group Selection Module & Focused Inspector**:
   - In `AgentPermissionsView.vue`, replace the horizontal grid cards with an interactive **Rule Group Selector Module**:
     - Clicking the module reveals a grouped list of available groups (Built-in group section + Custom group section with rule counts).
     - At the very bottom of the selector list, render a prominent `+ 创建安全规则组` (Create Rule Group) action.
   - When a rule group is selected, the view displays its focused metadata card (with a Delete button for custom groups) and the specific rules belonging to that group.
4. **Dedicated Create Rule Group View**:
   - Clicking `+ 创建安全规则组` transitions the view into a dedicated creation page/subview with back-navigation (`← 返回安全规则组`).
   - The form provides name, identifier ID, category scope, description, and multi-select checklist of existing rules to include.

## Capabilities

### Modified Capabilities
- `security-rule-engine`: Modify rule groups requirement to mandate dynamic persistence and lifecycle management (create, delete, protect built-in, unbind on deletion) alongside concise default naming.
- `web-cockpit-frontend`: Update Agent Permissions view requirement to feature the interactive Rule Group Selector module, focused group inspection, and dedicated group creation view.

## Impact

- **Backend**:
  - `src/backend/app/models/security_rule.py`: Add `SecurityRuleGroup` database model or persistent storage table.
  - `src/backend/app/rules/models.py`: Update `BUILTIN_RULE_GROUPS` with simplified names.
  - `src/backend/app/api/v1/rules.py`: Add `POST /api/v1/rules/groups` and `DELETE /api/v1/rules/groups/{id}` endpoints.
  - `src/backend/app/schemas/rule.py`: Add `RuleGroupCreateRequest` schema.
- **Frontend**:
  - `src/frontend/src/views/AgentPermissionsView.vue`: Overhaul rule groups section from top cards to selector dropdown + focused detail view + dedicated create group subview.
  - `src/frontend/src/stores/ruleStore.ts`: Add `createRuleGroup` and `deleteRuleGroup` store actions.
  - `src/frontend/src/i18n/index.ts`: Update translations for concise group names and new UI actions.
- **Database**:
  - New table `security_rule_groups` or schema migration for storing custom rule groups.
