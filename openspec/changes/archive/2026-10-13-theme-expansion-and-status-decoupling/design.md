# Design: Theme System Expansion and Semantic Status Decoupling

## Context

hzrukazeCockpit previously defined 4 skins in `tokens.css` and `themeStore.ts`: `warm`, `warm-dark`, `notion`, and `notion-dark`. Because early implementations reused the theme-specific primary variable (`var(--theme-primary)`) to color status badges and connection indicators, selecting the red-accented Notion skin resulted in critical semantic confusion: online devices, healthy gateways, and approved execution gates displayed with red text and badges. Furthermore, user feedback requested high-contrast monochromatic themes (`pure-light`, `pure-dark`), a cyber-pastel theme (`blue-pink`), and renaming the Notion themes to hzrukaze identity.

See `proposal.md` for background and motivation.

## Goals / Non-Goals

**Goals:**
- Decouple operational status representations (green for healthy/online/approved, amber for warning/negotiating/pending, red for offline/error/blocked) from theme primary palettes, ensuring uniform status visibility across all themes.
- Expand theme options to 7 total themes (`warm`, `warm-dark`, `hzrukaze`, `hzrukaze-dark`, `pure-light`, `pure-dark`, `blue-pink`).
- Rebrand Notion themes to `hzrukaze` while providing complete backward-compatibility for persisted user preferences.
- Supply dedicated terminal xterm palettes matching each new visual theme.
- Ensure all theme selection cards and settings controls render responsively with no screen overflow.

**Non-Goals:**
- Custom user-defined CSS theme upload or arbitrary color picker functionality.
- Modifying backend telemetry schemas, WebSocket protocol definitions, or Temporal workflow payloads.
- Altering core layout geometry or navigation hierarchies of the cockpit.

## Decisions

### Decision 1: Two-Tier Separation of Visual Theme Tokens vs. Semantic Status Tokens
- **Design**:
  - Tier 1 (Theme Tokens in `tokens.css` scoped by `[data-theme="..."]`): Control canvas surfaces (`--theme-bg-stage`), card containers (`--theme-bg-card`), typography (`--theme-text-title`), borders, shadows, and interactive brand buttons (`--theme-primary`).
  - Tier 2 (Semantic Status Tokens in `:root` and Tailwind utility classes): Declare immutable status tokens (`--status-online: #10b981`, `--status-offline: #f43f5e`, `--status-warning: #f59e0b`) and use standardized utility combinations:
    - Online/Healthy/Approved: `bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/30`, dot `bg-emerald-500 animate-pulse`.
    - Warning/Connecting/Suspended: `bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/30`, dot `bg-amber-500 animate-ping`.
    - Offline/Unreachable/Blocked: `bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/30`, dot `bg-rose-500`.
- **Alternatives Considered**:
  - *Keep overriding status colors per theme*: Rejected because themes with red or pink primaries will always corrupt green/red industrial semantics.

### Decision 2: Theme Persistence & Backward-Compatible Aliasing
- **Design**:
  - `SkinTheme` in `themeStore.ts` expands to `"warm" | "warm-dark" | "hzrukaze" | "hzrukaze-dark" | "pure-light" | "pure-dark" | "blue-pink"`.
  - In `initTheme()`, legacy values `"notion"` and `"notion-dark"` stored in `localStorage` are mapped automatically to `"hzrukaze"` and `"hzrukaze-dark"`.
  - In `tokens.css`, CSS selector grouping is maintained:
    ```css
    [data-theme="hzrukaze"], [data-theme="notion"] { ... }
    [data-theme="hzrukaze-dark"], [data-theme="notion-dark"] { ... }
    ```
- **Alternatives Considered**:
  - *Hard-breaking rename discarding old storage*: Rejected as it resets returning users' preferences back to the default `warm` theme.

### Decision 3: Color Palette Specifications for New Themes
- **`pure-light` (亮色纯白黑)**:
  - Canvas: `#f8fafc`
  - Cards: `#ffffff` with crisp high-contrast border `rgba(0, 0, 0, 0.12)`
  - Typography: `#0f172a` (title), `#334155` (body), `#64748b` (muted)
  - Primary: `#18181b` (hover: `#27272a`)
- **`pure-dark` (暗色纯黑白)**:
  - Canvas: `#000000` (true OLED black)
  - Cards: `#09090b` / `#121214` with titanium border `rgba(255, 255, 255, 0.12)`
  - Typography: `#ffffff` (title), `#e4e4e7` (body), `#71717a` (muted)
  - Primary: `#f4f4f5` (hover: `#ffffff`, dark button label)
- **`blue-pink` (蓝白粉)**:
  - Canvas: `#edf4f9` with subtle gradient `linear-gradient(135deg, #e3edf7 0%, #f7e8f0 100%)`
  - Cards: `#ffffff` with delicate pink border `rgba(236, 72, 153, 0.15)`
  - Typography: `#1e243d` (twilight navy title), `#434866` (body)
  - Primary: `#3b82f6` (tech blue)
  - Accent: `#ec4899` (sakura pink)

### Decision 4: WebPTY Terminal XTerm Palettes
- In `WebPtyTerminalView.vue`:
  - `pure-light`: Light background `#f8fafc`, crisp text `#0f172a`, cursor `#0f172a`.
  - `pure-dark`: Pitch black background `#000000`, pure white text `#ffffff`, cursor `#ffffff`.
  - `blue-pink`: Deep midnight blue background `#0f172a`, ice cyan text `#e2e8f0`, pink cursor `#ec4899`.
  - All terminal themes share fixed ANSI green (`#10b981`) and ANSI red (`#ef4444`) to preserve CLI command output fidelity.

### Decision 5: Connection Rate Threshold Dynamic Color in Dashboard
- In `DashboardView.vue`, `connectionRate` calculation:
  - `≥ 90%`: `text-emerald-500` (Excellent)
  - `70% - 89%`: `text-amber-500` (Degraded / Warning)
  - `< 70%`: `text-rose-500` (Critical / Substantial Offline)

## Risks / Trade-offs

- **[Risk] High-contrast black button in `pure-light` / white button in `pure-dark` requires inverted label text**
  → **Mitigation**: Specify explicit text contrast utility classes (`text-white` on dark buttons, `text-black` on white buttons) in component button definitions and theme tokens.
- **[Risk] SRE operators accustomed to clicking the theme cycle button in the sidebar**
  → **Mitigation**: Update `toggleTheme()` in `themeStore.ts` to cleanly sequence through all 7 themes in order.
- **[Risk] Existing custom widgets or tags referencing `warm-tag-teal`**
  → **Mitigation**: Preserve `.warm-tag-teal` classes in `main.css` for backwards styling while redirecting operational state badges to dedicated `.status-badge-*` classes.
