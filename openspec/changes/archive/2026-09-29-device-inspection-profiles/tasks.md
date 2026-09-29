# Tasks: Device Inspection Profiles and Snapshot Persistence

## 1. Documentation & Specification Alignment

- [x] 1.1 Author standalone design document `docs/markdown/服务架构与本地部署/11-设备状态快照采集器与自定义命令集设计.md` detailing architecture, profile schema, skip-on-blank logic, and snapshot persistence, and verify file is complete and formatted.
- [x] 1.2 Update `docs/markdown/服务架构与本地部署/09-Web前端设计与视觉规范.md` by adding Section 4.5 (Inspection Profiles Management HUD, device drawer selector defaulting to unconfigured, and task monitor skipped visual indicators) without modifying unrelated sections, and verify formatting.
- [x] 1.3 Update `docs/markdown/项目制作与编写过程.md` to record the ADR and roadmap milestone for inspection command profiles, and verify consistency.


## 2. Data Models & Pre-seeded Baselines

- [x] 2.1 Implement `InspectionProfile` and `DeviceSnapshot` models in `src/backend/app/models/inspection.py` with timestamp mixins, unique name index, and command list structure, and verify model definitions.
- [x] 2.2 Add nullable `inspection_profile_id` foreign key column and relationship to `src/backend/app/models/device.py` (`DeviceAsset`), and verify Alembic/schema compatibility.
- [x] 2.3 Define built-in baseline profiles (`cisco-default-inspection`, `huawei-default-inspection`, `linux-default-inspection`) in `src/backend/app/services/snapshot/defaults.py`, and verify structure.


## 3. Snapshot Collector Service Implementation

- [x] 3.1 Implement `SnapshotCollectorService` in `src/backend/app/services/snapshot/collector.py` with profile resolution and explicit skip-on-blank evaluation (`inspection_profile_id is None` returns `SKIPPED`).
- [x] 3.2 Implement physical snapshot file writing under `data/snapshots/{device_id}/{trace_id}_{phase}_{slug}.cfg` and SHA-256 fingerprint generation.
- [x] 3.3 Implement database persistence recording `DeviceSnapshot` entries with SHA-256 hash and file path reference, returning structured `SnapshotExecutionResult`.


## 4. Verification and Regression Testing

- [x] 4.1 Create unit and integration tests in `tests/test_inspection_collector.py` validating: (a) profile creation and built-in protection; (b) skip-on-blank behavior when profile is None; (c) snapshot file persistence and SHA-256 calculation.
- [x] 4.2 Run full test suite with `uv run pytest ../../tests/` from `src/backend/` and verify 100% pass rate.
- [x] 4.3 Run `uv run ruff check .` across the backend codebase and verify 0 warnings and 0 errors.

