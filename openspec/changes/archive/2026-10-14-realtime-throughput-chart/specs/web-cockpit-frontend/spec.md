# Spec Delta

## MODIFIED Requirements

### Requirement: Modular Extensible Dashboard
The system SHALL provide a modular dashboard workspace (`DashboardView`) presenting system health telemetry, active agent status reflecting the configured `agentMode` (1/1 unified agent in Single Agent mode vs 2/2 dual agents in Dual Agent mode), device inventory counts, pending security approvals, and real-time command execution throughput. The dashboard SHALL support modular widget placement and provide an extensible slot architecture allowing custom widgets to be declared and rendered.

In Live mode, the command throughput monitor SHALL compute and display true real-time execution throughput (`ops/s`) across a rolling time-window buffer derived from actual audit records. The chart SHALL feature a clean, minimal vertical (Y-axis) coordinate reference displaying dynamic peak, mid-point, and baseline (`0`) scale values alongside the unit label `ops/s`. To preserve visual clarity and breathing room, the chart SHALL utilize subtle ghost-ticks and a single muted baseline rather than prominent full-width cross-chart dashed grid lines. The monitor SHALL run a real-time interval ticker that smoothly shifts rolling time buckets and decays throughput to zero when no new commands are processed, rendering an idle state ("待命就绪 0 ops/s") when no commands have been dispatched. Each bar SHALL support interactive hover states displaying exact throughput and average latency. Custom widgets SHALL only display operator-configured cards without synthetic defaults.

#### Scenario: Viewing default telemetry widgets
- **WHEN** user navigates to the Dashboard workspace
- **THEN** the dashboard renders modular cards for active agent status (adapting to single or dual agent mode), connected devices, pending gate approvals, and command execution rate with animated sparklines and stat pills

#### Scenario: Viewing dynamic agent telemetry in Single Agent mode
- **WHEN** user navigates to the Dashboard workspace with `agentMode` set to `single`
- **THEN** the dashboard renders the agent status card displaying `1 / 1 (全栈运维智能体 在线)`

#### Scenario: Viewing dynamic agent telemetry in Dual Agent mode
- **WHEN** user navigates to the Dashboard workspace with `agentMode` set to `dual`
- **THEN** the dashboard renders the agent status card displaying `2 / 2 (双 Agent 协同 在线)`

#### Scenario: Live mode idle throughput state
- **WHEN** user views the Dashboard workspace in Live mode with zero command execution audit records
- **THEN** the throughput and latency monitor renders an idle readiness card ("暂无实时命令吞吐与网络延迟数据") with status "待命就绪 (0 ops/s | 延迟: 0ms)", without hardcoded throughput bars or synthetic latency values

#### Scenario: Real-time throughput rolling window and minimal Y-axis scale
- **WHEN** commands are dispatched and executed across managed devices
- **THEN** the throughput chart dynamically scales its vertical Y-axis peak and mid-point values, plots real-time `ops/s` bars against a muted baseline without disruptive full-width dashed grid lines, and shifts rolling time buckets leftward at periodic tick intervals

#### Scenario: Hovering throughput bar for detail inspection
- **WHEN** an operator hovers over an active throughput bar
- **THEN** the system displays a lightweight tooltip overlay containing the exact throughput rate (`X ops/s`) and average command latency (`Y ms`) for that time bucket
