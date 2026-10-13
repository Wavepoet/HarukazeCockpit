# Design: Manageable Rule Groups and Focused WebUI Architecture

## Context

In hzrukazeCockpit, the security defense system evaluates commands through hierarchical precedence: `Device Extra Rules` > `Device Assigned Rule Groups` > `Global Baseline Rules`. Rule groups aggregate individual security rules (e.g. `CMD-LNX-001`, `CMD-NET-WL-001`) and are assigned to devices via `DeviceAsset.extra_metadata["rule_groups"]`.

Previously, rule groups existed only as static in-memory constants in `src/backend/app/rules/models.py` with verbose names, and were rendered as static cards in `AgentPermissionsView.vue`. This design introduces database persistence for custom rule groups, backend CRUD with automated device unbinding, and a restructured UI featuring a group selector module and a dedicated group creation subview.

## Goals / Non-Goals

**Goals:**
- Provide database persistence for custom rule groups with `SecurityRuleGroup` model (`id`, `name`, `description`, `target_category`, `is_builtin`, `rule_ids`).
- Simplify default built-in group names: `Linux 基线`, `网络基线`, `高危拦截`, `只读巡检`.
- Implement API endpoints: `POST /api/v1/rules/groups` (create) and `DELETE /api/v1/rules/groups/{id}` (delete with cascade device unbind).
- Redesign `AgentPermissionsView.vue` Tab 1 to replace horizontal static cards with an interactive Rule Group Selector module and focused group inspection.
- Provide an integrated Create Rule Group subview accessible from the bottom of the selector dropdown.

**Non-Goals:**
- Altering the command evaluation hierarchy or the internal rule matching algorithms in `RuleEngine`.
- Editing built-in rule groups (they remain protected immutable system baselines).
- Full multi-tenant RBAC permissions (single administrator cockpit model preserved).

## Decisions

### 1. Data Model & Storage Architecture

**Choice:** Add `SecurityRuleGroup` to `src/backend/app/models/security_rule.py`:
- `id: Mapped[str] = mapped_column(String(64), primary_key=True)`
- `name: Mapped[str] = mapped_column(String(128), nullable=False)`
- `description: Mapped[str] = mapped_column(Text, default="")`
- `target_category: Mapped[str] = mapped_column(String(32), default="all")`
- `is_builtin: Mapped[bool] = mapped_column(Boolean, default=False)`
- `rule_ids: Mapped[list[str]] = mapped_column(JSON, default=list)`

**Rationale:** Storing `rule_ids` as a JSON array of rule identifier strings matches the existing pattern used in `DeviceAsset.extra_metadata["rule_groups"]` and in `RuleGroupInfo`. It avoids unnecessary join overhead while preserving flexibility for dynamic rule composition.

**Alternative Considered:** Many-to-many join table between `SecurityRuleGroup` and `SecurityRule`. Rejected because rules can also be added dynamically and JSON representation is lightweight and matches the serialization contracts across backend and frontend.

### 2. Built-in vs. Custom Groups Aggregation & Lifecycle

- Built-in groups (`linux_baseline`, `network_baseline`, `lethal_defense`, `readonly_inspection`) remain predefined in `src/backend/app/rules/models.py` with `is_builtin = True`.
- `GET /api/v1/rules/groups`:
  1. Loads built-in groups.
  2. Queries `SecurityRuleGroup` records from SQLite.
  3. Returns a unified list of `RuleGroupResponse` objects.
- `DELETE /api/v1/rules/groups/{id}`:
  1. Rejects deletion if ID belongs to `BUILTIN_RULE_GROUPS` (HTTP 400 Bad Request).
  2. Deletes the database record.
  3. Automatically scans `DeviceAsset` rows and strips the deleted group ID from any `extra_metadata["rule_groups"]` list, preventing orphaned assignments.

### 3. Frontend View State & Workflow (UI Architecture)

In `AgentPermissionsView.vue`:
- Introduce a reactive subview state `currentTab1Mode: 'inspect' | 'create_group'`.
- In `'inspect'` mode:
  - **Rule Group Selector Module**:
    - Displays current group with icon, name, badge (`内置` or `自定义`), and rule count.
    - Clicking toggles a dropdown panel displaying:
      - Section 1: 内置安全组 (Built-in)
      - Section 2: 自定义安全组 (Custom), with a delete trash icon on each custom group.
      - Section 3: Bottom action `+ 创建安全规则组` (Create Rule Group).
  - **Focused Group Inspector**:
    - Displays the active group header (title, description, platform, rule count).
    - If custom, renders a prominent "删除此安全组" (Delete Group) button with confirmation modal.
    - Renders a clean table containing the specific rules belonging to this group, with live enabled/disabled toggles.
- In `'create_group'` mode:
  - Header: Back navigation `← 返回安全组列表`.
  - Form Fields:
    - 安全组名称 (Group Name, required)
    - 安全组标识 ID (Group ID, auto-slugged or customizable)
    - 适用平台 (Platform Category: all, server, network)
    - 描述信息 (Description)
  - Rule Selection Table:
    - Lists all available security rules in the system with search filter and multi-select checkboxes.
  - Footer: "保存并创建安全组" and "取消" buttons.

## Risks / Trade-offs

- **[Risk]** Deleting a group referenced by devices could cause inconsistency during command simulation.  
  → **Mitigation**: Backend `DELETE /api/v1/rules/groups/{id}` executes an atomic database transaction that updates all referencing devices' `extra_metadata`.
- **[Risk]** Custom group ID conflicts with built-in group IDs.  
  → **Mitigation**: `POST /api/v1/rules/groups` validates ID uniqueness against both `BUILTIN_RULE_GROUPS` and existing DB records.
