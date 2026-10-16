# Design: Nocturne Glassmorphism Theme Architecture

## Context

The `hzrukazeCockpit` web frontend utilizes a decoupled token system:
- Pinia `themeStore` maintains `currentTheme` (`SkinTheme`) and sets `document.documentElement[data-theme]`.
- `tokens.css` defines scoped CSS custom properties (`--theme-bg-stage`, `--theme-bg-card`, `--theme-text-title`, `--theme-primary`, `--theme-border`, `--theme-shadow`, etc.) for each `[data-theme]`.
- `main.css` applies global backdrop filters, typography, and component card transitions.
- `SettingsView.vue` renders interactive theme selection tiles.

See `proposal.md` for problem motivation and scope.

## Goals / Non-Goals

**Goals:**
- Provide a cinematic, production-grade Nocturne Glassmorphism theme adhering strictly to user style rules (uncolored glass borrowing ambient light, directional lighting, champagne gold accent, spring physics, and SVG noise).
- Guarantee zero layout shift: existing DOM structures, flex/grid layouts, and component sizing remain 100% identical.
- Guarantee zero regression: existing themes (`warm`, `warm-dark`, `hzrukaze`, `pure-dark`, etc.) remain completely untouched.
- Provide seamless, instantaneous theme switching via `SettingsView`.
- Clean up the obsolete `WebUI_demo/` directory.

**Non-Goals:**
- Refactoring Vue component hierarchies or altering page layouts.
- Adding third-party CSS or icon libraries.
- Modifying backend APIs or data persistence models.

## Decisions

### 1. Optical Token Mapping in `tokens.css`
- **Stage Background**: Deep night ink `#0B1322` with a radial gradient combining Moonlight Steel Blue (`rgba(124,156,196,0.25)`) and Deep Steel Blue (`rgba(51,81,122,0.3)`) light wells.
- **Glass Panels**: Uncolored white transparency `rgba(255, 255, 255, 0.08)` for cards (`--theme-bg-card`) and `rgba(255, 255, 255, 0.05)` for secondary panels (`--theme-bg-card-secondary`). This strictly complies with the `< 15%` opacity rule.
- **Primary & Accent Color**: Single champagne gold `#E4B863` (`--theme-primary`) with `#F3DCA8` hover text and translucent champagne background (`rgba(228, 184, 99, 0.15)`) for key actions.
- **Directional Shadows**:
  ```css
  --theme-shadow: 0 16px 40px rgba(3, 7, 18, 0.5), inset 0 1px 0 rgba(255, 255, 255, 0.22), inset 0 -1px 0 rgba(2, 6, 16, 0.35);
  --theme-shadow-lg: 0 24px 64px rgba(3, 7, 18, 0.6), inset 0 1px 0 rgba(255, 255, 255, 0.32), inset 0 -1px 0 rgba(2, 6, 16, 0.35);
  ```
- **Borders & Radii**: `rgba(255, 255, 255, 0.15)` default, `rgba(255, 255, 255, 0.32)` hover/active; `--theme-radius: 24px` (`rounded-3xl`), `--theme-radius-sm: 16px` (`rounded-2xl`).

### 2. Viewport-Level Atmospheric Stage & Noise Layer in `main.css`
- To prevent scroll repaint jitter and excessive GPU recalculation, ambient radial light wells and the 2.5% SVG `feTurbulence` grain overlay will be mounted on fixed pseudo-elements scoped strictly to `[data-theme="glassmorphism"] body::before` and `body::after` with `pointer-events: none`.
- Apply `backdrop-filter: blur(60px) saturate(180%)` to `.cockpit-sidebar` and `.interactive-card` specifically under `[data-theme="glassmorphism"]`.

### 3. Spring Physics & Micro-Interactions
- Use spring easing `cubic-bezier(0.16, 1, 0.3, 1)` and `duration: 500ms` for cards, buttons, and hover transitions under the glassmorphism theme.
- Card hover activates `-translate-y-1` and intensified directional top-rim luminance.

### 4. Settings View Integration
- Add the `glassmorphism` option in `SettingsView.vue`'s `themeOptions` array with palette preview `["#0B1322", "#7C9CC4", "#E4B863", "rgba(255,255,255,0.08)"]`.
- Update `zh-CN` (`夜航玻璃拟态`) and `en-US` (`Nocturne Glassmorphism`) translation dictionaries.

### 5. WebUI Demo Deletion
- Safely remove `WebUI_demo/` (containing `1/` and `2/`) using file removal operations.

## Risks / Trade-offs

- **[Risk] High GPU consumption from `backdrop-blur-[60px]` on lower-spec machines**  
  → *Mitigation*: Limit heavy blur to major container surfaces (sidebar, main panels, modal overlays) rather than nested child items; use hardware acceleration (`transform: translateZ(0)`).
- **[Risk] Contrast degradation over translucent glass**  
  → *Mitigation*: Use pure white headers (`#ffffff`), `rgba(255, 255, 255, 0.8)` for body text, and `rgba(255, 255, 255, 0.6)` for secondary captions, maintaining WCAG AA contrast (≥ 4.5:1) against the `#0B1322` dark background.
- **[Risk] Style leakage to other themes**  
  → *Mitigation*: All glassmorphism rules are strictly nested under `[data-theme="glassmorphism"]` selectors.
