# Tasks

## 1. Theme Tokens & Styling Foundation

- [x] 1.1 Define complete `[data-theme="glassmorphism"]` CSS variables in `src/frontend/src/assets/styles/tokens.css` (including deep ink `#0B1322` stage, `rgba(255,255,255,0.08)` uncolored glass cards, `#E4B863` champagne gold primary accent, directional top/bottom inset shadows, and `rounded-2xl`/`rounded-3xl` radii) and verify CSS syntax validity.
- [x] 1.2 Implement atmospheric background lighting, 2.5% SVG `feTurbulence` grain noise overlay, and `backdrop-blur-[60px]` + `backdrop-saturate-[180%]` card/sidebar styles in `src/frontend/src/assets/styles/main.css` strictly scoped under `[data-theme="glassmorphism"]`.

## 2. Store & Settings Integration

- [x] 2.1 Add `glassmorphism` to `SkinTheme` type, valid theme lists, and theme cycling logic in `src/frontend/src/stores/themeStore.ts`.
- [x] 2.2 Add Nocturne Glassmorphism option in `themeOptions` within `src/frontend/src/views/SettingsView.vue` and add translation entries to `src/frontend/src/locales/zh-CN.json` and `src/frontend/src/locales/en-US.json`.

## 3. WebUI Demo Cleanup & Build Verification

- [x] 3.1 Delete the obsolete `WebUI_demo/` directory and verify that git status reflects its complete removal.
- [x] 3.2 Run frontend type-check and build (`npm run build` in `src/frontend`) to verify zero bundling or type errors and confirm layout stability across themes.
