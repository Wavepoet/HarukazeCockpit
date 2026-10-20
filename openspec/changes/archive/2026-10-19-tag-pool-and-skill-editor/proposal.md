# Proposal

## Why

In `hzrukazeCockpit`, operators organize managed assets using tags and configure domain-specific SRE skills and MCP servers for AI agents. Currently, tags can only be created or removed when editing individual device connection forms; there is no centralized way to view tag distribution, rename tags across all devices, or delete tags globally. Furthermore, in the AI Settings workspace, skill cards and MCP server cards are read-only tiles without the ability to inspect their full system prompt instructions, edit their markdown content online, or delete skills and MCP servers from a unified inspection modal.

Implementing global tag management and centered inspection/editing modals for skills and MCP servers gives operators full governance over asset tagging and AI agent behavior.

## What Changes

- **Global Tag Management in Connection Configurations (`ConnectionConfigView`)**:
  - Add a dedicated "Tag Management" (`标签管理`) button next to the filter capsules in `ConnectionConfigView`.
  - Provide a centered modal for the global tag pool supporting:
    - **View**: Display all system tags, device association count, and list of associated devices.
    - **Add**: Create a new standalone tag into the global tag pool.
    - **Edit / Rename**: Rename a tag inline and atomically propagate the rename to all associated devices via `deviceStore.updateDevice`.
    - **Delete**: Remove a tag globally with cascading unbinding from all associated devices and storage synchronization.
- **Skill Inspector and Online Markdown Editor in Settings (`SettingsView`)**:
  - Make all skill cards clickable in the Skills Registry.
  - Clicking a skill card opens a centered modal with backdrop dimming (`bg-black/60 backdrop-blur-sm`) matching the Cockpit's dark/crimson UI style.
  - Display skill metadata: ID, localized name, platform category, and active toggle.
  - Provide a full Markdown instruction editor allowing operators to review and directly edit the skill's instructions/prompts online, with changes persisted to `settingsStore` (`localStorage`).
  - Add a prominent red "Delete Skill" (`删除此技能`) button in the modal with confirmation to remove custom or active skills.
  - Seed default built-in skills with comprehensive SRE markdown instructions matching the backend `SKILL_CATALOG`.
- **MCP Server Inspector and Deletion in Settings (`SettingsView`)**:
  - Make MCP server cards clickable to open a centered MCP inspector modal.
  - Display MCP server details (name, endpoint, status), connectivity test trigger, and a prominent "Delete MCP Server" (`删除此 MCP 服务`) button.
- **Localization**:
  - Add comprehensive bilingual i18n keys for tag pool management, skill inspection/markdown editing, and MCP deletion dialogs in `src/frontend/src/i18n/index.ts`.

## Capabilities

### Modified Capabilities
- `web-cockpit-frontend`: Extends `ConnectionConfigView` with global tag pool CRUD operations and extends `SettingsView` with interactive skill inspection/online markdown editing modals and MCP server inspection/deletion modals.

## Impact

- **Frontend Components & Views**:
  - `src/frontend/src/views/ConnectionConfigView.vue`: Adds tag pool management modal and batch tag update logic.
  - `src/frontend/src/views/SettingsView.vue`: Adds skill inspector modal with live Markdown editor and MCP inspector modal with deletion controls.
  - `src/frontend/src/stores/settingsStore.ts`: Enriches default skills with full markdown instruction content and updates mutation helpers.
  - `src/frontend/src/i18n/index.ts`: Adds i18n translation entries for both Chinese and English locales.
- **Backend APIs**:
  - No breaking schema changes required. Existing `PATCH /api/v1/devices/{id}` endpoints via `deviceStore.updateDevice` support tag metadata updates.
