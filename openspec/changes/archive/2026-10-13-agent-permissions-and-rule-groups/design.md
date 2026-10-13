# Design: Agent Permissions & Rule Groups Governance

## Context

The backend already contains an ultra-fast compiled in-memory `RuleRegistry`, a `DryRunService`, and full CRUD endpoints in `/api/v1/rules`. Managed devices are stored in `device_assets` with an `extra_metadata: JSON` column.

However, the existing `AgentPermissionsView.vue` does not connect to these backend systems, displaying hardcoded non-persisted dropdowns. This design bridges the frontend permissions view with the backend rule engine, introducing hierarchical rule groups and device-level extra rules without schema breaking changes.

## Goals / Non-Goals

**Goals:**
- Provide 4 built-in default rule groups:
  1. `linux_baseline` (Linux Server Baseline Group)
  2. `network_baseline` (Network Equipment Baseline Group)
  3. `lethal_defense` (High-Risk Lethal Defense Group)
  4. `readonly_inspection` (Read-Only Inspection Pass Group)
- Support user-defined custom rule creation with pattern matching (regex/wildcard), category, platform, action (`ALLOW`, `REQUIRE_APPROVAL`, `BLOCK`), and risk level.
- Store device-assigned rule groups (`rule_groups: list[str]`) and device-specific extra rules (`extra_rules: list[dict]`) inside `DeviceAsset.extra_metadata`.
- Implement hierarchical command interception: Device Extra Rules > Device Assigned Rule Groups > Global Baseline Rules > Fallback.
- Redesign `AgentPermissionsView.vue` with responsive visual components adhering to Cockpit design tokens (`#121316` / `#1c1d22`).

**Non-Goals:**
- Heavy external OPA / Rego daemon deployment (preserve the sub-millisecond native Python compiled regex engine).
- Multi-tenant enterprise RBAC user permission trees (keep focus on Agent-to-Device command execution safety).

## Decisions

### 1. Rule Groups Representation
- **Decision**: Define built-in rule groups as structured metadata mapping to rule IDs, and support custom rule groups in database rules.
- **Rationale**: Avoids creating extra relational tables or running heavy Alembic migrations. Rules can carry a `group_id` or tag, allowing group-based filtering and instant lookup.

### 2. Device Persistence via `extra_metadata`
- **Decision**: Persist assigned rule groups and device-specific custom rules in `DeviceAsset.extra_metadata`:
  ```json
  {
    "rule_groups": ["linux_baseline", "lethal_defense"],
    "extra_rules": [
      {
        "id": "DEV-EXT-1",
        "name": "Block restart payment service",
        "pattern": "systemctl\\s+(?:restart|stop)\\s+payment",
        "action": "BLOCK",
        "risk_level": "HIGH",
        "reason": "Production payment service cannot be restarted directly by Agent"
      }
    ]
  }
  ```
- **Rationale**: Seamlessly supported by PostgreSQL JSONB / SQLite JSON without downtime or schema migrations, while being natively editable through `PATCH /api/v1/devices/{id}`.

### 3. Hierarchical Interception Pipeline in DryRunService
- **Decision**: In `DryRunService.simulate()`, accept optional `device_id` and evaluate in strict hierarchy:
  1. **Device Extra Rules**: Inspect `extra_rules` on the target device. If matched, return verdict immediately.
  2. **Device Bound Rule Groups**: Inspect all rules belonging to the device's assigned `rule_groups`. If matched, return verdict.
  3. **Global Baseline Rules**: Match against category/platform baseline rules in `RuleRegistry`.
  4. **Permissive Fallback**: Default to `ALLOW` if no destructive or approval rule was triggered.
- **Alternatives Considered**: Evaluating all rules and only taking the most restrictive. However, giving device-specific extra rules first-order precedence allows operators to explicitly whitelist an emergency command on a specific machine.

### 4. UI Architecture in `AgentPermissionsView.vue`
- **Decision**: Split the view into two main tabs plus an interactive bottom testing panel:
  - **Tab 1: 规则组与规则库 (Rule Groups & Policies)**:
    - Overview cards for the 4 built-in groups and custom groups.
    - Filterable rule table with enable/disable switches, edit and delete buttons.
    - "Add Custom Rule" modal with pattern helpers (wildcard-to-regex auto converter) and action badges.
  - **Tab 2: 设备规则治理与个性化 (Device Governance & Overrides)**:
    - Connected device list with inline multi-select tags for assigned rule groups.
    - "Extra Rules" modal/drawer to configure private overrides for any specific device.
  - **Interactive Dry-Run Bench**:
    - Live command tester with device selector, instant evaluation trace, and visual verdict badge.

## Risks / Trade-offs

- **[Risk] User enters malformed regular expressions in custom rules**  
  → *Mitigation*: Validate regex syntax using `re.compile()` in both the frontend modal and backend `POST /api/v1/rules` before saving, displaying an audible inline error message if invalid.
- **[Risk] State desynchronization between database updates and memory registry**  
  → *Mitigation*: Backend calls `sync_service.refresh_engine_from_db()` immediately after any rule creation, edit, or deletion to atomically swap the in-memory compiled index.
