# Design: Device Inspection Profiles and Snapshot Persistence

## Context

The system currently possesses `DeviceAsset` persistence (Part 1), `LinuxSSHAdapter` and `NetworkSSHAdapter` with `CommandGateway` protocol dispatch (Part 2), `RuleEngine` pre-execution security interception, and `SandboxExecutionService` for isolated data processing (Part 3). See `proposal.md` for problem motivation and scope.

All command interaction streams are currently logged to `data/logs/{device_id}/{run_id}.log`. In preparation for Part 4 (Temporal Saga distributed transaction rollback) and Part 6 (Web Cockpit HUD), we require an authoritative, tamper-evident snapshot persistence layer combined with user-controllable inspection profiles.

## Goals / Non-Goals

**Goals:**
- Provide `InspectionProfile` entity supporting user-defined profile names and ordered lists of inspection CLI commands.
- Provide pre-seeded built-in profiles for Cisco IOS (`cisco-default-inspection`), Huawei VRP (`huawei-default-inspection`), and Linux hosts (`linux-default-inspection`).
- Add nullable `inspection_profile_id` to `DeviceAsset`.
- Implement strict "skip-on-blank" logic: when a device has no inspection profile configured, the collector skips collection without issuing commands or failing.
- Persist snapshots under `data/snapshots/{device_id}/{trace_id}_{phase}_{slug}.cfg` and metadata in `device_snapshots` with SHA-256 digests.
- Document architectural design in standalone `docs/markdown/服务架构与本地部署/11-设备状态快照采集器与自定义命令集设计.md`, update frontend specifications in `docs/markdown/服务架构与本地部署/09-Web前端设计与视觉规范.md`, and update roadmap in `docs/markdown/项目制作与编写过程.md`.

**Non-Goals:**
- Automatic tag-based heuristic matching (explicitly excluded per operator request to enforce deterministic explicit binding).
- Full Vue 3 frontend UI implementation (this change defines data models, backend collector service, and Cockpit HUD UI visual/interaction contracts in documentation; frontend component implementation belongs to Part 6).
- Real-time diff syntax highlighting in backend (diff visualization is delegated to frontend HUD or compute sandbox).

## Decisions

### 1. Dual-Tier Storage Architecture: DB Metadata + File System Config Blobs
- **Decision**: Store snapshot metadata, timestamps, and SHA-256 fingerprints in PostgreSQL table `device_snapshots`, while storing raw configuration text under `data/snapshots/{device_id}/`.
- **Rationale**: Network configurations (e.g. `show running-config`) can span several megabytes. Storing large text blobs in PostgreSQL tables causes vacuum bloat and high memory consumption. File system storage allows zero-copy streaming, direct sandbox volume mounting, and simple Unix diff tools.
- **Alternatives Considered**:
  - *Storing entire config in PostgreSQL text column*: rejected due to database table bloat and high memory footprint during query scans.
  - *S3 / MinIO object storage*: rejected to avoid introducing an additional infrastructure daemon for local deployments.

### 2. Explicit Binding with Safe Skip-on-Blank Default
- **Decision**: `DeviceAsset.inspection_profile_id` is an optional foreign key defaulting to `NULL`. When resolving the inspection profile for a device:
  ```text
  If device.inspection_profile_id is NULL:
      return SnapshotStatus.SKIPPED  # Do NOT execute inspection commands
  Else:
      load profile and execute commands
  ```
- **Rationale**: Respects operator intent and avoids unexpected load or security interference on sensitive production assets that do not require state capture.
- **Alternatives Considered**:
  - *Fallback to platform default automatically*: rejected because an operator may intentionally wish to leave a device unmonitored or un-inspected during changes.

### 3. Built-in Profile Seed Pattern
- **Decision**: Built-in profiles are marked with `is_builtin = True`. Operators can view or clone them into new custom profiles, but cannot delete or rename them.
- **Rationale**: Guarantees that standard platforms always have an out-of-the-box baseline template available.

## Risks / Trade-offs

- **[Risk] Slow inspection command execution blocking workflow** →
  *Mitigation*: Each command entry in a profile supports an independent `timeout_sec` (defaults to 60s for full configs, 10s for brief tables). Commands are executed asynchronously through `CommandGateway`.
- **[Risk] Disk consumption from unbounded snapshot growth** →
  *Mitigation*: Snapshots are isolated by device ID (`data/snapshots/{device_id}/`) and named with immutable `trace_id`. A future maintenance task or cron can purge snapshots older than N days using file timestamps.
