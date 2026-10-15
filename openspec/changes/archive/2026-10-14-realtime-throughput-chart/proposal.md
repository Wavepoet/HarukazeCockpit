# Proposal

## Why

The command throughput chart in `DashboardView` currently computes bar heights directly from the execution latency (`duration_ms`) of the last 12 audit records fetched once upon initial mount. It does not measure genuine throughput (operations per second), lacks real-time time-window rolling updates, and lacks a vertical (Y-axis) coordinate reference scale, making operational capacity difficult to observe and verify.

## What Changes

- Transform the throughput metric in `DashboardView` to compute true real-time throughput (`ops/s`) across a rolling time window.
- Add an ultra-minimalist Y-axis coordinate scale displaying dynamic peak/mid/baseline (`0`) values with concise `ops/s` units.
- Implement ghost-ticks and subtle baseline boundaries without distracting cross-chart grid lines, maintaining an ultra-clean aesthetic.
- Introduce a real-time rolling ticker and polling sync mechanism that smoothly rolls time-window buckets to the left and decays to zero when no commands are executed.
- Add interactive hover tooltips on bars displaying exact bucket throughput (`ops/s`) and average latency (`ms`).

## Capabilities

### New Capabilities
None.

### Modified Capabilities
- `web-cockpit-frontend`: Update `DashboardView` throughput chart to measure real-time operations per second (`ops/s`), add minimal Y-axis scale and tick markers without heavy dashed grid lines, and implement rolling time-window decay.

## Impact

- Frontend: `src/frontend/src/views/DashboardView.vue` chart presentation and polling lifecycle.
- Localization: `src/frontend/src/i18n/index.ts` keys for throughput labels and tooltips.
- Backend/APIs: No breaking changes; continues consuming existing `/api/v1/audit-logs` endpoint with lightweight periodic synchronization.
