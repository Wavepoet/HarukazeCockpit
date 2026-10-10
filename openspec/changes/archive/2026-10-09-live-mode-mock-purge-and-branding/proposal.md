# Proposal: Purge Live Mode Mock Remnants and Enforce Official Branding

## Summary
Purge all synthetic, hardcoded, and demo fallbacks from the Web Cockpit when operating in Live Mode (`isMockMode = false`), and replace the placeholder robot head icon on the empty Agent Cockpit screen with the official `hzrukaze` geometric brand logo.

## Problem Statement
Previously, even after configuring the system to default to Live mode, several views retained synthetic placeholder data:
1. Agent Cockpit displayed pre-filled mock conversations and a generic robot icon when empty.
2. Agent Monitor displayed a fallback 5-step pipeline and fake alerts even when no change run existed in the database.
3. Logs and Reports view displayed hardcoded acceptance report `rep-live-01` and inspectors `ins-live-01`/`ins-live-02`.
4. Dashboard view displayed hardcoded throughput bars (`[42, 68, ...]`), fake rolling latency metrics, and 3 demo custom widgets.
5. Connection Config view hardcoded `正常连接 (18ms)` in the device status column.
6. The database seeded demo change runs and audit records that mimicked live operations.

## Proposed Changes
1. **Chat Cockpit**: Empty chat state in Live mode with a clean readiness card featuring the official `hzrukaze` geometric SVG logo and quick intent tags.
2. **Workflow & Alerts Monitor**: Display truthful empty states ("当前无正在执行的工单任务", "系统运行平稳，无安全告警") instead of synthesized fallback steps.
3. **Repository Logs & Reports**: Return empty arrays in Live mode when database audit logs and generated reports are empty.
4. **Dashboard Telemetry**: Dynamically derive throughput and latency from real audit records; render a clean idle ready state (`待命就绪 0 ops/s`) when no commands have run.
5. **Connection Latency**: Remove hardcoded `18ms`; display measured latency only upon actual probe completion.
6. **Database Hygiene**: Truncate demo seeded runs and audit records so that initial database queries return `total: 0`.

## Impacted Capabilities
- `web-cockpit-frontend`: Updated layout, telemetry, empty states, and brand iconography.
