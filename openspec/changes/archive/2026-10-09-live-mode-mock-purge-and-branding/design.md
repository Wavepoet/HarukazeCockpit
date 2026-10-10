# Design: Live Mode Mock Purge and Official Branding

## Architectural Overview
This change guarantees strict isolation between Live mode (truthful zero-state telemetry reflecting PostgreSQL database reality) and Mock mode (in-memory demonstration sandbox).

## Key Design Decisions
1. **Empty State Truthfulness**:
   - Live mode must never synthesize placeholder steps, mock conversation threads, fake report summaries, or synthetic throughput bars.
   - When database records count is zero, render dedicated empty-state readiness cards with guidance copy.
2. **Dynamic Telemetry Derivation**:
   - `DashboardView.vue`: Calculate real rolling throughput and average network latency from `auditStore.logs.duration_ms`. When `auditStore.logs.length === 0`, render an idle state badge (`待命就绪 (0 ops/s | 延迟: 0ms)`).
   - `ConnectionConfigView.vue`: Display `正常在线 (就绪)` by default; only show `(${latency}ms)` when an operator initiates a live probe.
3. **Official Project Branding in Empty State**:
   - `AgentCockpitView.vue`: Replace generic robot SVG with the official `hzrukaze` isometric cube logo, binding `fill="var(--theme-logo-color)"` so it harmonizes across warm, dark, and notion themes.
4. **Local Storage Decoupling**:
   - Clear legacy `localStorage` keys on launch to prevent browser cache from forcing Mock mode on startup.
