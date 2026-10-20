# Design

## Context

See `proposal.md` for overall motivation.

In the Cockpit frontend, asset tags are stored on each device (`dev.tags: string[]`, stored in `extra_metadata.tags` in the backend database). While individual device forms allowed editing tags for that specific device, there was no centralized tag pool interface to view tag frequency across devices, rename tags across all devices, or delete tags globally.

In the Settings workspace, AI skills are managed via `settingsStore.skills` (backed by `localStorage.hz_skills`) with built-in defaults (`defaultSkills`). Currently, clicking a skill item card does nothing; skills cannot be inspected in full, their prompt instructions cannot be customized online in markdown, and neither skills nor MCP servers have an inspection modal with deletion support.

## Goals / Non-Goals

**Goals:**
- Provide a responsive, centered Global Tag Pool modal in `ConnectionConfigView.vue` with real-time tag counts, associated device listings, inline tag renaming across all devices, global tag deletion across all devices, and new tag creation.
- Implement a centered Skill Inspector modal in `SettingsView.vue` with backdrop dimming (`bg-black/60 backdrop-blur-sm`), allowing operators to view and directly edit skill name, description, and Markdown instructions, and to delete the skill with confirmation.
- Implement an MCP Server Inspector modal in `SettingsView.vue` supporting connectivity testing, detail viewing, and deletion with confirmation.
- Pre-populate default built-in skills with comprehensive SRE markdown instructions aligned with the backend `SKILL_CATALOG`.

**Non-Goals:**
- Modifying backend database schema: `extra_metadata.tags` and existing `PATCH /api/v1/devices/{id}` endpoints already support arbitrary tags.
- Building a multi-user collaborative tag locking system; operations run on the local client and persist via API.

## Decisions

### 1. Tag Pool State & Propagation
- **Decision**: Derive the tag pool dynamically from `deviceStore.devices` while also supporting an optional custom tag registry in `localStorage` for tags created before being assigned to any device.
- **Propagation on Rename**: When an operator renames tag `oldTag` to `newTag`, iterate over all devices in `deviceStore.devices` where `dev.tags.includes(oldTag)`. Replace `oldTag` with `newTag` in each device's tags list and invoke `deviceStore.updateDevice(dev.id, { extra_metadata: { ...dev.extra_metadata, tags: newTags } })`.
- **Propagation on Delete**: Iterate over all devices containing `targetTag`, filter it out from `tags`, and save.
- **Alternatives Considered**: Creating a dedicated backend Tag table. Rejected because tags are lightweight labels stored in JSON `extra_metadata`; client-orchestrated batch updates are clean, transparent, and require zero database migrations.

### 2. Skill Detail Modal & Markdown Editor
- **Decision**: Modal design with backdrop dimming (`bg-black/60 backdrop-blur-sm`) and scale-in animation (`animate-modal-enter`) centered on screen, matching the Cockpit's dark/crimson theme. The modal incorporates:
  - Header: Skill name, ID pill, category badge, and active status toggle.
  - Body: Skill name & description inputs, and an editable monospaced textarea (`font-mono text-xs`) for Markdown instructions with line count and clean spacing.
  - Footer: Prominent red [Delete Skill] button on the left, [Cancel] and [Save Changes] on the right.
- **Content Synchronization**: Built-in default skills in `settingsStore.ts` will include full instruction text (e.g. SRE diagnostics, Docker ops, Firewall audits, BGP inspections). Custom skills uploaded via `.md` already have `skill.content`. When saved, changes persist to `settingsStore.skills` and `localStorage.hz_skills`.

### 3. MCP Inspector Modal
- **Decision**: Clicking any MCP card opens a centered inspector modal showing the server's name, endpoint, and status pill, with connectivity probe button and a red [Delete MCP Server] button that triggers `settingsStore.removeMcpServer(mcp.id)`.

## Risks / Trade-offs

- **[Risk] Batch device updating failure during tag rename** → Mitigation: Use `Promise.allSettled` to execute updates, track any failures, notify the operator via toast, and refresh device list from the server upon completion.
- **[Risk] Built-in skill deletion recovery** → Mitigation: If an operator deletes a built-in skill, provide a subtle "Reset to Defaults" option in the UI or allow re-adding default skills if desired.
