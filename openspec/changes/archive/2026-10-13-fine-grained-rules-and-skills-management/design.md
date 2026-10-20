# Design

## Context

See `proposal.md` for overall motivation. HarukazeCockpit currently uses a static 4-group structure for security rules and a static 4-item skill definition dictionary in backend and frontend localStorage.

## Goals / Non-Goals

**Goals:**
- Provide 8 granular built-in rule groups mapping specific command scopes (containers, host firewall, storage/power, routing protocols, link interfaces, network system, and read-only diagnostics) with 100% backward compatibility for existing baseline bindings.
- Seed production-grade Linux and Network SRE skills into backend and frontend registries.
- Allow operators to drag-and-drop or upload custom `.md` skill files in the Web UI, with client-side frontmatter validation and error toasts for non-skill/non-markdown files.
- Add an About section at the bottom of the Settings page featuring project logo, name, version `1.12.0`, and architecture highlights in pure monochrome with red accents.

**Non-Goals:**
- Arbitrary executable script plugins (skills remain structured prompt-level operational instructions and behavioral guidelines).
- Remote skill marketplace/remote repository downloading in this iteration.

## Decisions

### 1. Fine-Grained Security Rule Groups with Composite Aliases
- **Decision**: Define 8 distinct domain groups in `app/rules/models.py`:
  - `container_ops`: Docker, Podman, K8s commands (`docker rm`, `docker prune` requiring approval, `docker ps/inspect` allowed).
  - `server_network_defense`: Host iptables, nftables, firewalld (`iptables -F` blocked, edits requiring approval).
  - `system_power_storage`: Lethal commands (`rm -rf /`, `mkfs`, `dd`, `shutdown`, `reboot`).
  - `linux_readonly_diagnostic`: Fast-pass whitelisted diagnostic probes (`top`, `ps`, `free`, `df`, `ss`, `uptime`).
  - `routing_protocol_defense`: Dynamic routing protection (BGP, OSPF, route policy changes requiring approval).
  - `interface_link_defense`: Port status and link changes (`shutdown` on critical interfaces requiring approval).
  - `network_system_config`: Configuration erasure and reload (`write erase`, `reload`, `format flash:`).
  - `network_readonly_telemetry`: Fast-pass network read-only diagnostics (`show *`, `display *`, `ping`, `traceroute`).
- **Backward Compatibility**: `linux_baseline` and `network_baseline` remain valid group identifiers that resolve to the union of their respective domain groups in `RuleEngine.get_all_group_rule_ids()`.

### 2. Client-Side Markdown Skill Drag & Drop and Metadata Parser
- **Decision**: Implement a client-side parser in `src/utils/skillParser.ts` (or `settingsStore.ts`) that handles drag-and-drop `.md` files.
- **Validation**:
  - Check file extension (`.md`). If not `.md`, reject with error: `"仅支持上传 .md 格式的技能描述文件"` / `"Only .md skill files are supported"`.
  - Extract YAML Frontmatter (`--- ... ---`) or top-level Markdown headers for `name` and `description`. If neither can be extracted or file is empty, reject with error: `"Skill 文件格式不合法，缺少必要的 name 或 description 定义"`.
  - On success, generate a unique `id`, append to `settingsStore.skills`, set `enabled = true`, and persist in localStorage.

### 3. Dynamic Skills Prompt Mounting
- **Decision**: Expand `SKILL_DEFINITIONS` in `app/api/v1/agent.py` to include the standard Linux and Network SRE skills.
- Furthermore, allow the request payload of `/api/v1/agent/chat` to include custom skill prompts, so user-uploaded skills are automatically included in the Agent system prompt under `[已挂载激活的专属运维技能包 (Active SRE Skills)]`.

### 4. About Module Layout & Visual Identity
- **Decision**: Position the About section at the end of `SettingsView.vue`.
- Display brand logo (SVG emblem reflecting the cockpit terminal monitor and crimson core), version tag badge `v1.12.0`, platform name, and architectural highlights.

## Risks / Trade-offs

- **[Risk] Existing devices bound to `linux_baseline` losing rules** → **Mitigation**: Composite alias mapping in `RuleEngine.get_all_group_rule_ids()` aggregates the new sub-groups under the legacy ID.
- **[Risk] Malicious or huge markdown files dropped into the browser** → **Mitigation**: File size limit (e.g. 500 KB) and strict frontmatter validation before accepting into memory/localStorage.
