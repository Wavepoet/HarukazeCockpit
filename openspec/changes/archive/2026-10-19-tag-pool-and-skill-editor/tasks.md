# Tasks

## 1. Store & Localization Foundation

- [x] 1.1 Update `src/frontend/src/stores/settingsStore.ts` to enrich `defaultSkills` with complete Markdown instruction prompts matching `SKILL_CATALOG` in `src/backend/app/api/v1/agent.py`, and add update/delete helper actions for skills and MCP servers. Verify `settingsStore` compiles cleanly.
- [x] 1.2 Add bilingual i18n translation entries in `src/frontend/src/i18n/index.ts` for tag pool management (view, add, rename, delete), skill inspector modal (title, prompt editor, save, delete), and MCP inspector modal. Verify translations are accessible.

## 2. Global Tag Pool Management (`ConnectionConfigView`)

- [x] 2.1 Add the "Tag Management" trigger button next to the filter capsules and implement the centered Global Tag Pool modal in `src/frontend/src/views/ConnectionConfigView.vue`. Verify clicking the button opens the modal with tag list and associated device counts.
- [x] 2.2 Implement inline tag renaming in `ConnectionConfigView.vue`, propagating the rename to all associated devices via `deviceStore.updateDevice` and refreshing tag filter pills. Verify renaming updates all tagged devices.
- [x] 2.3 Implement tag deletion and new standalone tag creation in `ConnectionConfigView.vue`, unbinding deleted tags from all associated devices and persisting updates. Verify deleted tags disappear from filters and devices.

## 3. Skill Inspector & Online Markdown Editor (`SettingsView`)

- [x] 3.1 Make skill cards in `src/frontend/src/views/SettingsView.vue` interactive and open a centered modal with dark backdrop blur (`bg-black/60 backdrop-blur-sm`). Verify clicking any skill card opens the modal.
- [x] 3.2 Build the Skill Inspector modal in `SettingsView.vue` with metadata inputs, an online monospaced Markdown editor for instructions, and "Save Changes" persistence to `settingsStore`. Verify modified skill content is saved to `localStorage`.
- [x] 3.3 Add a prominent red "Delete Skill" button with confirmation prompt in the Skill Inspector modal. Verify confirming deletion removes the skill from `settingsStore` and updates the UI.

## 4. MCP Server Inspector & Deletion (`SettingsView`)

- [x] 4.1 Make MCP server cards clickable in `src/frontend/src/views/SettingsView.vue` to open a centered MCP Inspector modal with server details, connection status, connectivity test, and a prominent "Delete MCP Server" button. Verify clicking delete removes the server from `settingsStore`.

## 5. End-to-End Verification

- [x] 5.1 Run frontend build (`npm run build` or `vite build`) to verify zero TypeScript errors, component syntax errors, or broken imports.
