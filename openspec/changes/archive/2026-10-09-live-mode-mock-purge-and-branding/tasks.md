# Tasks: Live Mode Mock Purge and Official Branding

- [x] Purge seeded demo change runs and audit logs from PostgreSQL database
- [x] Clear synthetic pre-filled chat messages in Live mode (`chatStore.ts`)
- [x] Replace generic robot icon with official hzrukaze brand logo in Agent Cockpit empty state (`AgentCockpitView.vue`)
- [x] Purge 5-step fallback pipeline and mock alerts when no active runs exist in Live mode (`AgentMonitorView.vue`)
- [x] Purge hardcoded reports and inspection logs in Logs & Reports view (`LogsReportsView.vue`)
- [x] Dynamically compute throughput bars and average network latency from audit logs, showing clean idle state when 0 commands run (`DashboardView.vue`)
- [x] Remove hardcoded 3 custom widgets from Live mode in Dashboard view (`DashboardView.vue`)
- [x] Remove hardcoded `18ms` from device table in Connection Config view, showing measured latency on probe (`ConnectionConfigView.vue`)
- [x] Prevent localStorage poison from locking Mock mode across page refreshes (`modeStore.ts`)
- [x] Verify frontend build passes with 0 errors and restart services
