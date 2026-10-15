# Tasks

## 1. Real-Time Rolling Buffer & Lifecycle Engine

- [x] 1.1 Implement trailing 60-second rolling window buffer (12 buckets of 5s each) in `DashboardView.vue` that bins audit records by relative timestamp, and verify computed `ops/s` and average latency reflect actual throughput.
- [x] 1.2 Implement periodic log polling (every 3s) and window rolling ticker (every 5s) with clean timer disposal in `onUnmounted`, verifying that time buckets smoothly shift left and decay to zero when the system is idle.

## 2. Ultra-Minimal Y-Axis Scale & Ghost-Tick Visualization

- [x] 2.1 Build the left-aligned Y-axis coordinate column displaying dynamic Max, Mid, and 0 scale values with the `ops/s` unit label, verifying that the scale dynamically adapts to peak throughput.
- [x] 2.2 Implement subtle 3px ghost ticks and a single muted baseline while omitting all full-width dashed grid lines, verifying that the chart maintains high breathing room and clean alignment.
- [x] 2.3 Add interactive hover tooltips over individual throughput bars displaying exact `ops/s` and round-trip latency (`ms`), verifying readable overlays across dark and light themes.

## 3. Verification & Build Validation

- [x] 3.1 Verify truthful idle state rendering in `DashboardView.vue` when zero audit records exist ("待命就绪 (0 ops/s | 延迟: 0ms)").
- [x] 3.2 Execute frontend type checking and production build (`npm run build` in `src/frontend`), verifying zero TypeScript errors or broken styling tokens.
