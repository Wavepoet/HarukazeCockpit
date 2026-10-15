# Design

## Context

See `proposal.md` for problem background and motivation.

Currently, `DashboardView.vue` computes bar heights from `auditStore.logs.slice(-12).map(l => l.duration_ms)`. It queries `/api/v1/audit-logs` only on initial mount. The resulting chart displays execution latency of arbitrary past records rather than throughput over time, lacks interval polling/decay, has no vertical Y-axis scale, and features static time labels.

## Goals / Non-Goals

**Goals:**
- Provide a rolling time-window throughput buffer (e.g., 12 slices of 5s each, covering the trailing 60s) computing true operations per second (`ops/s`).
- Implement an ultra-minimalist Y-axis scale with dynamic peak, mid-point, and baseline (`0`) markers, labeled with `ops/s`.
- Eliminate disruptive full-width dashed grid lines in favor of clean ghost ticks and a single subtle horizontal baseline.
- Maintain a smooth interval ticker that shifts the window leftward, naturally decaying throughput to zero when the system is idle.
- Provide interactive hover inspection showing exact throughput and latency per time bucket.
- Ensure proper lifecycle management (`onMounted` timer initialization and `onUnmounted` cleanup).

**Non-Goals:**
- Introducing third-party charting libraries (ECharts, Chart.js, Recharts); the implementation remains pure Vue + Tailwind with SVG/CSS primitives to maintain minimal bundle footprint and full theme fidelity.
- Re-architecting backend APIs with WebSocket/SSE; lightweight periodic polling of `/api/v1/audit-logs` every 3 seconds provides sufficient real-time fidelity.

## Decisions

### Decision 1: Pure Tailwind & Reactive DOM Bar Chart over External Chart Libraries
- **Choice**: Implement the Y-axis, bars, and ghost-ticks directly in Vue template using Tailwind utility classes and theme tokens (`var(--theme-border-subtle)`, `var(--theme-primary)`).
- **Rationale**: Keeps bundle weight low, ensures instant theme switching across all 7 skins (`warm`, `hzrukaze`, `pure-dark`, etc.), and integrates seamlessly with existing UI tokens.
- **Alternatives Considered**: ECharts/Chart.js were rejected due to unnecessary ~300KB bundle overhead, canvas scaling complexities, and mismatch with CSS variable skinning.

### Decision 2: 60-Second Rolling Window Buffer Model
- **Choice**: Maintain an array of 12 time-bucket objects `{ timestamp: number, ops: number, avgLatency: number }`. Every tick (e.g. 5 seconds), the oldest bucket shifts out and a new bucket enters. Polled audit records with `timestamp` falling within bucket ranges increment the respective bucket counters.
- **Rationale**: Accurately reflects real-time operational tempo. When command execution ceases, bars naturally decay to zero as time passes, resolving the "frozen static chart" issue.
- **Alternatives Considered**: Direct mapping of the last 12 log entries regardless of time was rejected because a burst of commands 2 hours ago would remain permanently displayed as if currently active.

### Decision 3: Ultra-Minimal Ghost-Tick Y-Axis
- **Choice**: Render a compact left Y-axis column (32px width) showing 3 tick points (dynamic Max, Mid, and 0) with 3px subtle tick marks, completely omitting full-width horizontal dashed lines across the bar area.
- **Rationale**: Fulfills the user requirement for reducing grid line visual presence while providing clear scale reference and generous visual breathing room.
- **Dynamic Scale Formula**: `maxOps = Math.max(5, Math.ceil(peakBucketOps * 1.25))` with `midOps = Math.round(maxOps / 2)`.

## Risks / Trade-offs

- **[Risk: Browser tab background timer drift / memory leak]**  
  *Mitigation*: Clear the polling and rolling intervals in `onUnmounted()`. Clamp log slicing to prevent unbounded array growth in memory.
- **[Risk: Timestamp discrepancy between client and backend audit logs]**  
  *Mitigation*: Use relative delta offsets based on recent log reception and server ISO timestamps, falling back to local arrival intervals when necessary.
