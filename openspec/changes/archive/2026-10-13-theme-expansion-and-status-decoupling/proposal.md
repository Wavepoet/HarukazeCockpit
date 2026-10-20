# Proposal: UI Theme Expansion and Semantic Status Decoupling

## Why

Currently, HarukazeCockpit couples operational status indications (such as device connectivity, backend gateway health, terminal session status, and security gate approvals) directly with the theme's primary color (`--theme-primary`). In red-accented themes like Notion minimalist and Notion dark, this architectural flaw causes healthy states—such as online devices, connected gateways, and approved execution gates—to render in bright red, creating severe operational confusion for SRE engineers. Additionally, operators have requested richer visual options including high-contrast monochrome themes (pure white-black and pure OLED dark-white) as well as modern cyber-pastel aesthetics (blue-white-pink), along with rebranding the Notion-named skins to the platform's native identity (`hzrukaze`).

## What Changes

- **Theme Palette Expansion & Rebranding**:
  - Rebrand `notion` and `notion-dark` to **hzrukaze 极简风** (`hzrukaze`) and **hzrukaze 暗色** (`hzrukaze-dark`), while preserving backward-compatible alias resolution for existing `localStorage` keys and CSS theme selectors.
  - Add **亮色纯白黑** (`pure-light`): Ultra-clean Swiss monochrome with high-contrast slate-black text and crisp borders.
  - Add **暗色纯黑白** (`pure-dark`): OLED jet-black canvas with luminous titanium-silver highlights and pure white typography.
  - Add **蓝白粉** (`blue-pink`): Refreshing ice-blue and sakura-pink cyber-pastel visual system.
  - Update `themeStore.ts` with the expanded 7-theme palette cycle and reactive persistence.
  - Provide dedicated xterm color palettes in `WebPtyTerminalView.vue` for all new and rebranded themes.
- **Semantic Status Decoupling**:
  - Establish dedicated, theme-agnostic status CSS tokens in `tokens.css` (`--status-online`, `--status-offline`, `--status-warning`, and corresponding background/border variables).
  - Decouple device connectivity in `ConnectionConfigView.vue` and `AssetInventoryView.vue`: online devices strictly render emerald green (`text-emerald-500`, `bg-emerald-500/10`), offline render rose red (`text-rose-500`), and warning/degraded render amber (`text-amber-500`).
  - Decouple backend gateway and Temporal status in `CockpitSidebar.vue` and `SettingsView.vue`: healthy/live states strictly display emerald green indicators.
  - Decouple terminal connection state in `WebPtyTerminalView.vue`: `CONNECTED` strictly displays emerald green, `CONNECTING` displays amber, and `DISCONNECTED` displays rose red.
  - Decouple security rule verdicts and approval states in `AgentCockpitView.vue`, `AgentMonitorView.vue`, `LogsReportsView.vue`, and `AuditLogsView.vue`: approved/allowed/pass verdicts strictly display emerald green, while blocked/rejected verdicts display rose red.
  - In `DashboardView.vue`, colorize connection rate based on health thresholds rather than bound to `--theme-primary`.
- **Localization Updates**:
  - Add Chinese (`zh-CN`) and English (`en-US`) i18n keys for all 7 themes.

## Capabilities

### New Capabilities
*(None - this change enhances the existing frontend cockpit workspace)*

### Modified Capabilities
- `web-cockpit-frontend`: Modify skin selection specifications to support 7 themes, rebrand Notion themes to hzrukaze themes with alias compatibility, and enforce theme-decoupled semantic status colors (emerald green for online/healthy/approved, amber for warning/negotiating, rose red for offline/error/blocked) across all cockpit workspaces.

## Impact

- **Frontend Assets & Stores**: `src/frontend/src/assets/styles/tokens.css`, `src/frontend/src/assets/styles/main.css`, `src/frontend/src/stores/themeStore.ts`, `src/frontend/src/i18n/index.ts`.
- **Views & Components**: `SettingsView.vue`, `ConnectionConfigView.vue`, `AssetInventoryView.vue`, `DashboardView.vue`, `CockpitSidebar.vue`, `WebPtyTerminalView.vue`, `AgentCockpitView.vue`, `AgentMonitorView.vue`, `LogsReportsView.vue`, `AuditLogsView.vue`.
- **API & Backend**: Zero backend or API schema changes required; pure frontend design system and component presentation refactor.
