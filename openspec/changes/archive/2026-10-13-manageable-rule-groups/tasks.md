# Tasks

## 1. Backend Data Model and Built-in Group Refinement

- [x] 1.1 Update `BUILTIN_RULE_GROUPS` in `src/backend/app/rules/models.py` with concise names (`Linux 基线`, `网络基线`, `高危拦截`, `只读巡检`) and verify python syntax.
- [x] 1.2 Define `SecurityRuleGroup` database model in `src/backend/app/models/security_rule.py` with columns (`id`, `name`, `description`, `target_category`, `is_builtin`, `rule_ids`) and verify table creation.
- [x] 1.3 Add `RuleGroupCreateRequest` schema in `src/backend/app/schemas/rule.py` with pydantic validation.

## 2. Backend API for Rule Groups CRUD

- [x] 2.1 Update `GET /api/v1/rules/groups` in `src/backend/app/api/v1/rules.py` to merge built-in groups with database-persisted custom groups.
- [x] 2.2 Implement `POST /api/v1/rules/groups` in `src/backend/app/api/v1/rules.py` to persist custom rule groups and reject IDs colliding with built-ins.
- [x] 2.3 Implement `DELETE /api/v1/rules/groups/{id}` in `src/backend/app/api/v1/rules.py` guarding built-in groups and automatically unbinding deleted IDs from `DeviceAsset.extra_metadata`.
- [x] 2.4 Add backend pytest tests in `tests/test_rules_api_and_dry_run.py` validating group CRUD, protection of built-ins, and device unbind cascade.

## 3. Frontend Store and Client Integration

- [x] 3.1 Add `createRuleGroup` and `deleteRuleGroup` to `src/frontend/src/api/client.ts`.
- [x] 3.2 Update `src/frontend/src/stores/ruleStore.ts` with `createRuleGroup` and `deleteRuleGroup` actions and reactive state.
- [x] 3.3 Add bilingual strings for simplified group names, selector labels, and creation form in `src/frontend/src/i18n/index.ts`.

## 4. WebUI Component Redesign in AgentPermissionsView

- [x] 4.1 Replace top grid cards with interactive Rule Group Selector module in `AgentPermissionsView.vue` with dropdown showing built-in groups, custom groups (with delete trash icon), and bottom `+ 创建安全规则组` trigger.
- [x] 4.2 Implement focused group inspector showing active group header, delete button (for custom groups), and table of rules in this group.
- [x] 4.3 Implement dedicated Create Rule Group subview in `AgentPermissionsView.vue` with back navigation (`← 返回安全组列表`), form fields, and multi-select rule checklist.
- [x] 4.4 Run `npm run build` (`vue-tsc -b && vite build`) and backend pytest suite to verify end-to-end frontend and backend integrity.
