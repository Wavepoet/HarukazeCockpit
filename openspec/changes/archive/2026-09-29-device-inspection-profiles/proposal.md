# Proposal: Device Inspection Profiles and Snapshot Persistence

## Why

In enterprise mixed infrastructure operations, executing changes (especially long-running workflows or Saga distributed transactions) requires capturing baseline device states (Pre-Check) and validating outcomes (Post-Check). However:
1. Different device platforms (Cisco IOS, Huawei VRP, Linux) require completely different diagnostic commands (e.g. `show running-config` vs `display current-configuration` vs `ip a && df -h`).
2. Hardcoding inspection commands or blindly forcing inspections on every device violates the principle of least disruption and operator authority.
3. Users need the ability to define, name, and customize inspection command sets, choose which profile a device uses, and—critically—**if a device leaves the inspection profile unconfigured/blank, the collector must strictly skip inspection rather than executing arbitrary commands**.

## What Changes

- **Inspection Command Profiles (Data Model & Storage)**: Introduce `InspectionProfile` allowing users to create, name, edit, and manage custom sets of CLI inspection commands.
- **Built-in Baseline Defaults**: Pre-seed out-of-the-box profiles for Cisco (`cisco-default-inspection`), Huawei (`huawei-default-inspection`), and Linux (`linux-default-inspection`).
- **Device Asset Association with Skip-on-Blank Rule**: Extend device asset schema with `inspection_profile_id` (nullable). When unconfigured, execution engines and workers explicitly skip snapshot collection.
- **Dedicated Snapshot Persistence Layer**: Store raw clean snapshot configs under `data/snapshots/{device_id}/{trace_id}_{phase}_{slug}.cfg` and track metadata (SHA-256 fingerprint, timestamps, phase) in `device_snapshots`.
- **Cockpit HUD Frontend Specification**: Define UI interfaces for inspection profile management, device drawer profile selection dropdown (defaulting to `[Unconfigured - Skip Inspection]`), and task execution flow indicators.
- **Documentation Architecture Updates**: Author dedicated design document `docs/markdown/服务架构与本地部署/11-设备状态快照采集器与自定义命令集设计.md`, update `docs/markdown/服务架构与本地部署/09-Web前端设计与视觉规范.md` for HUD window specifications, and update `docs/markdown/项目制作与编写过程.md`.

## Capabilities

### New Capabilities
- `device-inspection-profiles`: Customizable inspection command sets, device-level binding with skip-on-blank behavior, dedicated snapshot persistence layer, and Cockpit HUD configuration specifications.

### Modified Capabilities
<!-- None: existing specs remain valid; this layers cleanly on top of device-adapters-and-protocols and database-persistence-and-models -->

## Impact

- **Database Models**: New tables `inspection_profiles` and `device_snapshots`, and foreign key column `inspection_profile_id` on `device_assets`.
- **Backend Services**: New snapshot collector service resolving device profile, executing inspection commands through `CommandGateway`, saving clean configs, and skipping when profile is None.
- **Documentation**: New architecture document `11-设备状态快照采集器与自定义命令集设计.md` and updates to frontend specification `09-Web前端设计与视觉规范.md` and roadmap `项目制作与编写过程.md`.
- **Frontend HUD**: New profile management view, device drawer dropdown selector, and task monitor step visualization.
