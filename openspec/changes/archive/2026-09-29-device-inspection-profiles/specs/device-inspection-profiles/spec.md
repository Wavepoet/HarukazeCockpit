# Spec Delta: Device Inspection Profiles and Snapshot Persistence

## Purpose

Enables operators to define, customize, and name multi-command inspection profiles for heterogeneous infrastructure, explicitly bind them to device assets with a safe skip-on-blank rule, and store tamper-evident state baselines in a dedicated snapshot persistence layer.

## ADDED Requirements

### Requirement: Customizable Inspection Command Profiles
The system SHALL provide inspection command profiles containing a unique profile name, optional description, target platform hint, built-in indicator, and an ordered sequence of inspection commands with individual timeout configurations.

#### Scenario: Creating a custom inspection profile
- **WHEN** an operator creates a profile named "Cisco-Core-BGP-Baseline" with commands `show running-config` and `show ip bgp summary`
- **THEN** the system SHALL validate the unique profile name, persist the profile entity, and make it available for device binding.

#### Scenario: Protection of built-in baseline profiles
- **WHEN** an operator attempts to delete a built-in profile (e.g. `cisco-default-inspection`)
- **THEN** the system SHALL reject the deletion request and preserve the built-in profile.

### Requirement: Device Binding and Skip-on-Blank Enforcement
The system SHALL allow device assets to optionally associate with an inspection profile, and SHALL strictly skip snapshot collection whenever a device's inspection profile is unconfigured (blank/null).

#### Scenario: Device with configured inspection profile
- **WHEN** a change task or workflow initiates on a device associated with an active inspection profile
- **THEN** the system SHALL invoke the collector to execute the profile's commands and record the snapshot status as collected.

#### Scenario: Device with blank inspection profile skips collection
- **WHEN** a change task or workflow initiates on a device where `inspection_profile_id` is null or unconfigured
- **THEN** the system SHALL NOT execute any inspection commands against the device, SHALL record the snapshot step status as skipped, and SHALL proceed directly to subsequent workflow steps without raising an error.

### Requirement: Dedicated Snapshot Persistence and Integrity Tracking
The system SHALL persist captured device snapshots into a dedicated storage hierarchy under `data/snapshots/{device_id}/`, calculate a SHA-256 integrity hash, and record snapshot metadata in the database.

#### Scenario: Successful snapshot persistence
- **WHEN** inspection commands execute successfully against a target device
- **THEN** the system SHALL write the cleaned output to `data/snapshots/{device_id}/{trace_id}_{phase}_{command_slug}.cfg`, compute its SHA-256 fingerprint, and record a `device_snapshots` entry with `trace_id`, `device_id`, `phase`, `sha256_hash`, and `file_path`.

#### Scenario: Hash equality check for configuration drift
- **WHEN** pre-change and post-change snapshots yield identical SHA-256 hashes
- **THEN** the system SHALL confirm that device configuration remained unchanged across the execution.

### Requirement: Cockpit HUD Visual Configuration and Status Indication
The Cockpit HUD interface SHALL provide management views for inspection profiles, device drawer binding selectors defaulting to unconfigured, and visual distinction between collected and skipped snapshots during task execution.

#### Scenario: Device drawer selector defaults to unconfigured
- **WHEN** an operator creates or edits a device asset in the Cockpit HUD
- **THEN** the inspection profile selector SHALL display "[未配置 - 禁用状态采集]" as the default initial choice, with a helper tooltip explaining that leaving it blank skips collection.

#### Scenario: Task monitor displays skipped status for unconfigured devices
- **WHEN** an operator views the execution timeline of a task running on a device without an assigned profile
- **THEN** the snapshot collection step SHALL display as muted/grayed out with label "[SKIPPED: 未配置采集命令集]" and allow the operator to inspect subsequent change execution steps.
