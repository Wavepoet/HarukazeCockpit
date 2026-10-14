# Tasks

## 1. Design Tokens, State Classes, and Theme Definitions

- [x] 1.1 In `src/frontend/src/assets/styles/tokens.css`, define immutable semantic state CSS tokens (`--status-online`, `--status-offline`, `--status-warning`, and their respective translucent background/border tokens) under `:root`, independent of `[data-theme]`.
- [x] 1.2 In `src/frontend/src/assets/styles/tokens.css`, define full CSS variable sets for `pure-light`, `pure-dark`, and `blue-pink`, and alias existing Notion theme selectors to `[data-theme="hzrukaze"], [data-theme="notion"]` and `[data-theme="hzrukaze-dark"], [data-theme="notion-dark"]`.
- [x] 1.3 In `src/frontend/src/assets/styles/main.css`, define reusable status badge and dot utility classes (`.status-badge-online`, `.status-badge-offline`, `.status-badge-warning`, `.status-dot-online`, etc.) and ensure button text contrast for monochromatic themes.

## 2. Theme Store, Lifecycle, and Localization

- [x] 2.1 In `src/frontend/src/stores/themeStore.ts`, expand `SkinTheme` type to include the 7 themes (`warm`, `warm-dark`, `hzrukaze`, `hzrukaze-dark`, `pure-light`, `pure-dark`, `blue-pink`), add backward-compatible alias normalization in `initTheme()`, and update `toggleTheme()` to cycle through all 7 themes.
- [x] 2.2 In `src/frontend/src/i18n/index.ts`, add Chinese (`zh-CN`) and English (`en-US`) translation keys for `settings.theme.hzrukaze`, `settings.theme.hzrukazeDark`, `settings.theme.pureLight`, `settings.theme.pureDark`, and `settings.theme.bluePink`.
- [x] 2.3 In `src/frontend/src/components/layout/CockpitSidebar.vue`, update the `themeLabel` computed property to display appropriate localized or formatted labels for all 7 themes.

## 3. Settings Workspace Theme Selector & Gateway State

- [x] 3.1 In `src/frontend/src/views/SettingsView.vue`, refactor the theme selection cards to a reactive collection covering all 7 themes with matching palette preview dots, active border indicators, and responsive grid layout.
- [x] 3.2 In `src/frontend/src/views/SettingsView.vue`, decouple the gateway healthy/unhealthy badge from `--theme-primary`, binding strictly to emerald green when online and rose red when offline.

## 4. Operational Semantic Status Decoupling in Core Views

- [x] 4.1 In `src/frontend/src/views/ConnectionConfigView.vue`, update device online/offline status dots and latency badges to use fixed emerald green (`text-emerald-500`, `bg-emerald-500/10`) and rose red, and display the count of actually online devices in the table header.
- [x] 4.2 In `src/frontend/src/views/AssetInventoryView.vue`, update device status badges and BGP state tags to fixed emerald green for online/established, amber for active/connecting, and rose red for offline/idle.
- [x] 4.3 In `src/frontend/src/views/DashboardView.vue`, colorize `connectionRate` percentage text dynamically based on health thresholds (≥90% green, 70-89% amber, <70% red), and decouple throughput/widget indicators from `--theme-primary`.
- [x] 4.4 In `src/frontend/src/components/layout/CockpitSidebar.vue`, decouple the backend service live indicator (`:8000 LIVE`) from `--theme-primary` to fixed emerald green.
- [x] 4.5 In `src/frontend/src/views/WebPtyTerminalView.vue`, update `statusTextClass` and `statusDotClass` to emerald green (`CONNECTED`), amber (`CONNECTING`), and rose red (`DISCONNECTED`), and add xterm terminal color profiles for `pure-light`, `pure-dark`, and `blue-pink`.
- [x] 4.6 In `src/frontend/src/views/AgentCockpitView.vue`, `AgentMonitorView.vue`, `LogsReportsView.vue`, and `AuditLogsView.vue`, ensure approval verdicts, gate resolutions, and compliance checks strictly render emerald green for approvals/passes and rose red for rejections/blocks.

## 5. Build Verification and Specification Validation

- [x] 5.1 Run `npm run build` in `src/frontend` and verify clean TypeScript typechecking and Vite production asset bundling.
- [x] 5.2 Run `openspec validate --change theme-expansion-and-status-decoupling` and verify that the OpenSpec change passes all schema and specification rules.
