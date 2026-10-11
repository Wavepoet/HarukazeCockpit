# Design

## Context

Device inspection commands in hzrukazeCockpit were previously hardcoded in Python dictionaries inside `src/backend/app/services/snapshot/defaults.py`. Operators had no straightforward way to view, modify, or add commands without changing application source code and restarting the server. Furthermore, the frontend connection configuration drawer (`ConnectionConfigView.vue`) presented a hardcoded, static dropdown.

See `proposal.md` for background and motivation.

## Goals / Non-Goals

**Goals:**
- Provide a clean Configuration-as-Code directory at top-level `collectors/` holding declarative YAML inspection templates.
- Support instant dynamic hot-reloading without application restarts or complex daemon reload signals.
- Support Style B (rich command specification) with robust fallbacks: optional `name` (falling back to file stem) and per-command timeouts/criticality (falling back to template/global defaults).
- Provide RESTful discovery endpoints (`GET /api/v1/collectors` and `GET /api/v1/collectors/{name}`).
- Refactor `SnapshotCollector` to resolve inspection commands dynamically from `CollectorTemplateManager`, while preserving the strict skip-on-blank rule.
- Enhance the Cockpit HUD frontend (`ConnectionConfigView.vue`) with dynamic template selection and an inline monospace command preview card.

**Non-Goals:**
- Web UI write/edit capabilities for YAML templates (operators edit files directly via SSH/IDE or manage via GitOps).
- Database synchronization or database persistence for templates (database `inspection_profiles` table remains deprecated and bypassed).
- Modifying the underlying snapshot capture engine (`NetmikoAdapter` / `LinuxSSHAdapter`) or file storage layout (`data/snapshots/{device_id}/...`).

## Decisions

### Decision 1: Project Root `collectors/` Directory Layout
- **Choice**: Store template files under `collectors/*.yaml` at the repository root.
- **Rationale**: Keeps configuration clearly separated from volatile runtime state (`data/`) and backend application code (`src/backend/`). Allows operations teams to manage inspection rules under version control without diving into backend source trees.
- **Alternatives Considered**:
  - `data/collectors/`: Rejected because `data/` is designated for runtime volatile data (snapshots, sqlite, ephemeral uploads), not source-controlled configuration.
  - `src/backend/app/rules/collectors/`: Rejected because it buries operator-facing files deep inside Python package hierarchies.

### Decision 2: Template Identifier and Fallback Strategy
- **Choice**: If a template defines `name: <identifier>`, use that as the primary unique ID. If `name` is omitted or empty, fall back to the filename stem (e.g., `linux-base.yaml` -> `linux-base`).
- **Rationale**: Eliminates redundancy for simple setups while allowing explicit semantic identifiers (e.g., `cisco-default-inspection` inside `cisco-default.yaml`).
- **Alternatives Considered**:
  - Requiring `name` explicitly: Too strict and causes template loading errors if an operator forgets the field.
  - Using filename only: Breaks backward compatibility with existing device asset bindings (`cisco-default-inspection`).

### Decision 3: Template Schema and Default Values (Style B)
- **Choice**: Full command schema with graceful defaults:
  ```yaml
  name: cisco-default-inspection       # Optional: defaults to filename stem
  platform: cisco_ios                 # Target platform hint (cisco_ios, huawei, linux, etc.)
  description: Cisco IOS inspection   # Optional: human-readable description
  default_timeout_sec: 30             # Optional: template-level timeout fallback (default: 30)
  commands:
    - command: show version           # Required: command string
      timeout_sec: 30                 # Optional: defaults to default_timeout_sec
      is_critical: true               # Optional: defaults to true
      description: Check OS version   # Optional: descriptive note
  ```
- **Rationale**: Gives operators fine-grained control over command timeouts (e.g., slow diagnostic commands) and failure behavior (whether failure halts the workflow or continues), while allowing single-line command definitions when defaults suffice.
- **Alternatives Considered**:
  - Style A (simple list of command strings): Inflexible; cannot configure per-command timeouts or criticality flags.

### Decision 4: Stateless On-Demand Template Loading
- **Choice**: `CollectorTemplateManager` scans and parses `collectors/*.yaml` on-demand whenever queried or executed.
- **Rationale**: The number of inspection templates in an enterprise cluster is typically tens of files (sub-millisecond parsing time). On-demand scanning guarantees 100% immediate hot-reloading with zero race conditions, no filesystem watcher thread leaks, and no cache invalidation complexity across multi-worker environments.
- **Alternatives Considered**:
  - Inotify / Watchdog background threads: Prone to race conditions during atomic file writes (editors using temp-and-rename), cross-platform discrepancies, and overhead.

### Decision 5: Frontend Inline Command Preview
- **Choice**: When a template is selected in `ConnectionConfigView.vue`, automatically fetch its detailed commands via `GET /api/v1/collectors/{name}` and display them in a compact, read-only monospace list with command count, individual timeouts, and criticality badges.
- **Rationale**: Operators immediately understand what diagnostic commands will be executed on the target hardware before saving connection settings or initiating workflows.

## Risks / Trade-offs

- **[Risk] Operator YAML Syntax Errors**: Operators may create malformed YAML or missing required fields.
  - **Mitigation**: `CollectorTemplateManager` wraps file loading in try/except blocks, logs descriptive warnings with the offending filename, skips invalid files without crashing the service, and provides validation diagnostics in the REST API response.
- **[Risk] Name Collisions**: Multiple YAML files specifying the same `name`.
  - **Mitigation**: The manager tracks registered names and logs a collision warning if a duplicate identifier is found, deterministically using the first sorted filename.
- **[Risk] Blank Template Configuration**: Device has `collector_template` set to `""` or `null`.
  - **Mitigation**: Strict skip-on-blank enforcement in `SnapshotCollector` ensures zero SSH commands are dispatched and logs "[SKIPPED: 未配置采集模板]".

## Migration Plan

1. Create `collectors/` directory at the project root with default YAML templates:
   - `cisco-default.yaml` (`name: cisco-default-inspection`)
   - `huawei-default.yaml` (`name: huawei-default-inspection`)
   - `linux-default.yaml` (`name: linux-default-inspection`)
2. Implement backend `CollectorTemplateManager` and wire into `SnapshotCollector`.
3. Expose REST endpoints under `/api/v1/collectors`.
4. Update frontend `ConnectionConfigView.vue` and API client.
5. All existing devices referencing default profile names will seamlessly continue working without database modifications.
