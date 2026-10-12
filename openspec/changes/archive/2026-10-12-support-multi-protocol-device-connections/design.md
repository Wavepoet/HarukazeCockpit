# Design

## Context

hzrukazeCockpit connects to Linux hosts and network equipment to perform inspection and configuration changes. As described in `proposal.md`, the platform previously assumed all connections operated over SSH on port 22.

The data model (`DeviceAsset`), the gateway (`DeviceAdapterGateway`), the OpenBao vault client (`OpenBaoClient`), and the Vue 3 frontend (`ConnectionConfigView.vue`) must support heterogeneous protocols where each protocol defines distinct default ports, credential structures, transport settings, and execution semantics.

## Goals / Non-Goals

**Goals:**
- Provide a first-class `protocol` field on device assets (`ssh`, `netconf`, `restconf`, `vendor_api`, `telnet`, `snmp`).
- Automatically synchronize default port when switching protocols, while preserving explicit user overrides.
- Dynamically render protocol-tailored credential and transport configuration panels in the Web Cockpit.
- Route execution and connection probes to protocol-specific adapters (`LinuxSSHAdapter`, `NetworkSSHAdapter`, `RestconfAdapter`, `VendorRestAdapter`, `NetconfAdapter`, `TelnetAdapter`, `SnmpAdapter`).
- Protect Web-PTY WebSocket endpoints by restricting interactive terminal sessions to stream CLI protocols (`ssh`, `telnet`).

**Non-Goals:**
- In-browser YANG model schema compiling or MIB tree visual navigation (YANG validation happens server-side or via device responses).
- Modifying the core `RuleEngine` evaluation logic (security policies continue to evaluate commands and RPCs before dispatch).

## Decisions

### Decision 1: Single `protocol` column and `extra_metadata.protocol_options`
- **Choice**: Add an indexed `protocol: str` column (default `"ssh"`) to `DeviceAsset`. Store protocol-specific options (such as `tls_verify`, `base_path`, `vendor_dialect`, `datastore`, `encoding`, `snmp_version`) inside the existing `extra_metadata["protocol_options"]` JSON column.
- **Alternatives considered**:
  - *Polymorphic database inheritance (table-per-protocol)*: Excessive schema complexity, harder migrations, and complicates common queries (like listing all devices).
  - *Flat columns for every protocol setting*: Schema pollution with dozens of nullable columns.
- **Rationale**: Keeps database migrations non-breaking, allows existing queries to remain intact, and provides flexibility for future protocols.

### Decision 2: Asynchronous HTTP stack via `httpx` for RESTCONF & Vendor REST
- **Choice**: Implement `RestconfAdapter` and `VendorRestAdapter` using `httpx.AsyncClient`.
- **Alternatives considered**: `aiohttp` or `requests`.
- **Rationale**: `httpx` is already part of the project's dependencies, supports full HTTP/1.1 and HTTP/2, connection pooling, customizable SSL verification (`verify=False` for self-signed gear), and clean JSON serialization.

### Decision 3: Protocol-aware Web-PTY terminal boundary
- **Choice**: Check `device.protocol` at the WebSocket handshake in `src/backend/app/api/v1/pty.py`. If the device protocol is not `ssh` or `telnet`, reject the connection with WebSocket policy violation code (`1008`) and a clear error message. On the frontend, hide or disable the "Open Terminal" button for non-CLI devices.
- **Rationale**: Non-CLI protocols (like RESTCONF and SNMP) do not support interactive TTY character streaming. Attempting to start a PTY session would hang or fail with confusing error states.

### Decision 4: Dynamic Morphing Form in Vue 3
- **Choice**: In `ConnectionConfigView.vue`, implement an interactive Protocol Pill Selector. Use conditional rendering (`v-if="newDevice.protocol === '...'"`), watch `newDevice.protocol` to update default ports, and persist protocol options to `newDevice.protocol_options`.
- **Rationale**: Preserves a clean single-modal workflow without confusing tab sprawl, keeping high information density aligned with the platform's black-and-white minimalist design language.

## Risks / Trade-offs

- **[Risk] Self-signed SSL certificates on enterprise network devices**: Enterprise switches frequently use untrusted self-signed TLS certificates, causing requests to fail SSL verification.
  - **Mitigation**: Expose an explicit `tls_verify` toggle in the RESTCONF/API form. Default to `false` (with a security hint) so devices connect out-of-the-box in lab and internal network environments.
- **[Risk] Missing optional native libraries**: Protocols like NETCONF or SNMP may have heavy C-extension dependencies.
  - **Mitigation**: Implement adapters with lightweight async primitives or graceful fallbacks. If an optional third-party library is not installed, raise an informative `DeviceAdapterError` explaining the missing dependency.
