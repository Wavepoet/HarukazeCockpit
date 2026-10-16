# Proposal: Add Nocturne Glassmorphism Theme and Clean Legacy WebUI Demo

## Why

Currently, `hzrukazeCockpit` provides 7 visual themes across warm, dark, and minimalist styles, but lacks an atmospheric, cinematic dark glassmorphic theme tailored for nocturnal SRE/NetOps command center operations. Introducing the **Nocturne Glassmorphism (夜航玻璃拟态)** theme fulfills this need with a disciplined, high-end optical design system (deep ink background, colorless glass borrowing ambient light, directional highlights, and restrained champagne gold accent) without modifying any UI layouts or affecting existing themes. Concurrently, removing the historical standalone `WebUI_demo/` directory removes legacy redundancy and unifies all frontend presentation within the production Vue 3 application.

## What Changes

- **Add Nocturne Glassmorphism (`glassmorphism`) Theme**:
  - Register `glassmorphism` skin in `SkinTheme` and Pinia `themeStore` with cycling and local storage persistence.
  - Define complete design tokens under `[data-theme="glassmorphism"]` in `src/frontend/src/assets/styles/tokens.css` (deep ink stage `#0B1322`, white 5%-12% colorless glass cards, champagne gold `#E4B863` primary accent, directional top/bottom inset highlights and deep shadows).
  - Add atmospheric night stage styling in `src/frontend/src/assets/styles/main.css` including ambient radial light wells, `backdrop-blur-[60px]`, `backdrop-saturate-[180%]`, and full-viewport 2.5% SVG `feTurbulence` grain noise.
  - Add a dedicated selection card in `SettingsView.vue` and i18n locale keys (`zh-CN` / `en-US`) for instant theme switching.
- **Strict Layout & Isolation Preservation**:
  - Preserve 100% of the existing HTML layout, flex/grid structures, and operational features.
  - Isolate the glassmorphism rules so all 7 existing themes remain completely untouched.
- **Remove Obsolete `WebUI_demo/`**:
  - Remove `WebUI_demo/` (prototypes `1` and `2`) to keep repository clean.

## Capabilities

### New Capabilities
<!-- None: theme extension fits into the existing frontend capability -->

### Modified Capabilities
- `web-cockpit-frontend`: Expand the supported visual skin themes in System Settings from 7 to 8 by adding `glassmorphism` (夜航玻璃拟态), specifying its optical tokens and full-screen noise texture requirements.

## Impact

- **Frontend Code**: `src/frontend/src/stores/themeStore.ts`, `src/frontend/src/assets/styles/tokens.css`, `src/frontend/src/assets/styles/main.css`, `src/frontend/src/views/SettingsView.vue`, and locale files (`src/frontend/src/locales/zh-CN.json`, `src/frontend/src/locales/en-US.json`).
- **File System Cleanliness**: Deletion of `WebUI_demo/`.
- **APIs and Backend**: No impact. Purely frontend presentation and theme tokens.
