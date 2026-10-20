# Proposal

## Why

Currently, HarukazeCockpit organizes security rules into four coarse-grained baseline groups (`Linux 基线`, `网络基线`, `高危拦截`, `只读巡检`), making it difficult to grant fine-grained permissions (such as allowing Docker operations or routing telemetry without opening full baseline privileges). Additionally, SRE skills are hardcoded to a static set of four, without standard Linux host and network device domain skills, and lack the ability for operators to drag-and-drop custom `.md` skills directly from the Web interface. Finally, the settings view lacks an official About module displaying the project branding, identity, and version `1.12.0`.

This change refines the default security rule groups, equips the system with production-grade Linux and network device skills, enables drag-and-drop Markdown skill importing with validation, and integrates an About module into the settings view.

## What Changes

- **Fine-Grained Security Rule Groups**: Refine built-in rule groups from 4 broad groups into 8 modular domain-specific groups (Container Ops, Server Network Defense, System Power & Storage, Linux Readonly Diagnostics, Routing Protocol Defense, Interface & Link Defense, Network System & Storage, Network Readonly Telemetry), maintaining backward-compatible aggregate aliases for `linux_baseline` and `network_baseline`.
- **Expanded Linux & Network SRE Skills**: Seed standard domain skills into the platform:
  - Linux Host Health & Bottleneck Diagnostics (`linux-host-diagnostics`)
  - Docker Container & Network Lifecycle Ops (`docker-container-ops`)
  - Linux Host Network & Firewall Audit (`linux-firewall-audit`)
  - Network Troubleshooting & OSI Layer Diagnostics (`network-troubleshooter`)
  - BGP Routing & Peer Flap Inspection (`bgp-routing-inspection`)
  - Network Interface & Link Telemetry (`network-interface-telemetry`)
- **Web-Based Drag-and-Drop Skill Upload**: In the Settings view's Skills Registry, provide a dropzone and file selector supporting `.md` skill files. Validate file extension and metadata (rejecting non-markdown files and invalid/empty markdown lacking name/description with toast errors), parse content, and persist uploaded skills in local store so the AI Agent can immediately adopt them.
- **Settings "About" Section (v1.12.0)**: Add an About card at the bottom of the Settings view showcasing the project logo, name `HarukazeCockpit (智能运维驾驶舱与多 Agent 协同编排平台)`, version `1.12.0`, core architecture overview, and tech stack information consistent with the pure monochrome + crimson accent visual language.

## Capabilities

### Modified Capabilities

- `security-rule-engine`: Refine built-in rule groups into 8 domain-specific groups with backward-compatible aliases, updating group resolution logic and pre-flight evaluation.
- `web-cockpit-frontend`:
  - Enhance `SettingsView` with drag-and-drop Markdown skill upload, format validation, and toast error notifications.
  - Add an About section at the bottom of `SettingsView` displaying project logo, title, and version `1.12.0`.
  - Update `AgentPermissionsView` rule group selector and inspector to display the 8 refined built-in rule groups.
- `agent-orchestration-and-tools`: Expand SRE skills registry with Linux and Network device domain skills, supporting dynamic instruction assembly in the Agent runtime prompt.

## Impact

- **Backend**:
  - `app/rules/models.py`: Update `BUILTIN_RULE_GROUPS` definitions and aggregate resolution in `RuleEngine`.
  - `app/api/v1/agent.py`: Expand `SKILL_DEFINITIONS` to include the new Linux and Network device skills.
- **Frontend**:
  - `src/views/SettingsView.vue`: Add skill drag & drop dropzone, file validation, and About card at the bottom.
  - `src/stores/settingsStore.ts`: Add expanded default skills, skill upload/persistence actions.
  - `src/views/AgentPermissionsView.vue`: Support refined rule groups.
  - `src/i18n/index.ts`: Add internationalized labels for the 8 rule groups, new skills, upload hints, and About section.
