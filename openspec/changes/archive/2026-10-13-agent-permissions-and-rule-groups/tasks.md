# Tasks: Agent Permissions & Rule Groups Governance

## 1. Backend Rule Groups & Hierarchical Evaluation Engine

- [x] 1.1 Define 4 built-in default rule groups (`linux_baseline`, `network_baseline`, `lethal_defense`, `readonly_inspection`) and group metadata in `src/backend/app/rules/models.py` and `engine.py`, verifying rule mapping.
- [x] 1.2 Update `DryRunService.simulate` in `src/backend/app/rules/dry_run.py` and `AgentToolDispatcher` in `src/backend/app/services/agent/tools.py` to evaluate hierarchical precedence: `Device Extra Rules` > `Device Assigned Groups` > `Global Baseline Rules` > `Fallback`, verifying with unit tests.
- [x] 1.3 Extend `src/backend/app/api/v1/rules.py` to expose `/rules/groups` endpoint returning available rule groups and their associated rule IDs.

## 2. Frontend State & API Client Updates

- [x] 2.1 Extend `src/frontend/src/api/client.ts` and `src/frontend/src/stores/ruleStore.ts` with `createRule`, `deleteRule`, `updateRule`, and `getRuleGroups` methods, verifying typed responses.
- [x] 2.2 Update `src/frontend/src/stores/deviceStore.ts` with actions to update a device's assigned rule groups and extra rules via `api.updateDevice`, verifying state persistence.
- [x] 2.3 Add comprehensive bilingual (`zh-CN` and `en-US`) localization keys in `src/frontend/src/i18n/index.ts` covering rule groups, modal form labels, and test bench verdicts.

## 3. Web Agent Permissions & Execution Governance UI Revamp

- [x] 3.1 Overhaul `src/frontend/src/views/AgentPermissionsView.vue` into a responsive tabbed workspace: Tab 1 (Rule Groups & Policies), Tab 2 (Device Governance & Overrides), and bottom Interactive Dry-Run Sandbox.
- [x] 3.2 Implement the "Add Custom Rule" modal in `AgentPermissionsView.vue` with pattern helpers (wildcard/regex), verdict action selectors (`ALLOW`, `REQUIRE_APPROVAL`, `BLOCK`), and instant engine hot-reload feedback.
- [x] 3.3 Implement the Device Rule Governance table with interactive rule group tag assignments and a device-specific "Extra Rules" modal/drawer to configure private overrides.
- [x] 3.4 Implement the live interactive simulation bench in `AgentPermissionsView.vue` allowing operators to test commands against any device and view instant verdict traces.

## 4. Verification & Testing

- [x] 4.1 Run `npm run build` (`vue-tsc -b && vite build`) in `src/frontend` to verify clean TypeScript compilation and bundling.
- [x] 4.2 Execute backend pytest suite to verify rule group loading, hierarchy resolution, and simulation accuracy.
