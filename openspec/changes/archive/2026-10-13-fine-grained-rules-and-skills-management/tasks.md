# Tasks

## 1. Security Rule Engine Group Refinement

- [x] 1.1 Update `app/rules/models.py` with 8 fine-grained built-in rule groups (`container_ops`, `server_network_defense`, `system_power_storage`, `linux_readonly_diagnostic`, `routing_protocol_defense`, `interface_link_defense`, `network_system_config`, `network_readonly_telemetry`) and composite alias mappings, verifying via `pytest tests/test_rules_api_and_dry_run.py`
- [x] 1.2 Update `RuleEngine.get_all_group_rule_ids()` and group resolution in `app/rules/engine.py` to seamlessly aggregate composite baselines and fine-grained rule codes, verifying with dry-run evaluation tests

## 2. SRE Domain Skills Backend & Dynamic Prompt Mounting

- [x] 2.1 Expand standard SRE skill definitions in `app/api/v1/agent.py` to include `linux-host-diagnostics`, `docker-container-ops`, `linux-firewall-audit`, `network-troubleshooter`, `bgp-routing-inspection`, and `network-interface-telemetry`, verifying via skill catalog query
- [x] 2.2 Update `AgentRuntime.stream_chat` and request payload parsing to support dynamic mounting of custom uploaded skills into the Agent system prompt instructions

## 3. Frontend Skills Registry & Drag-and-Drop Markdown Upload

- [x] 3.1 Update `src/stores/settingsStore.ts` with expanded default skills and custom skill import actions with localStorage persistence
- [x] 3.2 Build the drag-and-drop / file selector dropzone in `src/views/SettingsView.vue`, implementing extension validation (`.md`), frontmatter metadata extraction, and error toast feedback for invalid files
- [x] 3.3 Update `src/views/AgentPermissionsView.vue` to display and govern the 8 fine-grained built-in rule groups
- [x] 3.4 Add complete Chinese and English i18n keys in `src/frontend/src/i18n/index.ts` for new rule groups, skills, upload toasts, and About section

## 4. Settings View About Section (v1.12.0) & Verification

- [x] 4.1 Implement the About card at the bottom of `src/views/SettingsView.vue` with the official cockpit brand logo, project title, version `1.12.0`, and architecture matrix
- [x] 4.2 Run backend pytest suite and verify frontend build (`npm run build`) to ensure zero regressions
