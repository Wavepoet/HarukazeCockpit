# Proposal

## Why

hzrukazeCockpit requires agentless management across hybrid enterprise infrastructures, including Linux servers and multi-vendor networking devices (Cisco, Huawei, Arista, Juniper, etc.). Currently, the implementation only supports SSH connections (Linux OpenSSH Exec/Python pipeline and Network CLI PTY), whereas enterprise networks rely on a diverse set of interfaces:
1. Modern programmable networks prefer **NETCONF** (RFC 6241) and **RESTCONF** (RFC 8040) or **Vendor REST APIs** (Arista eAPI, Cisco NX-API) for structured YANG data manipulation without fragile CLI text parsing;
2. Legacy access equipment still relies on **Telnet** in isolated management segments;
3. Lightweight alive checks and telemetry monitoring frequently use **SNMP** (v2c/v3).

Operators need to select the appropriate protocol per device in the Web Cockpit, with the system dynamically adapting configuration fields, default ports, authentication credentials, and backend execution routing.

## What Changes

- **Multi-Protocol Data Model & Persistence**:
  - Add `protocol` field (`ssh`, `netconf`, `restconf`, `vendor_api`, `telnet`, `snmp`) to `device_assets` table and `DeviceAsset` model.
  - Store protocol-specific parameters in `extra_metadata.protocol_options` (e.g. `tls_verify`, `base_path`, `vendor_dialect`, `datastore`, `encoding`, `snmp_version`).
  - Extend OpenBao Vault credential integration to securely hold bearer tokens, API keys, and SNMP community strings alongside existing passwords and private keys.
- **Backend Adapter Gateway & Protocol Drivers**:
  - Extend `DeviceAdapterGateway.resolve_adapter_class` to route by `protocol` in addition to category/platform.
  - Implement `RestconfAdapter` (HTTPS / YANG JSON via `httpx`), `VendorRestAdapter` (JSON-RPC for eAPI / NX-API), `NetconfAdapter` (XML-RPC over SSH 830), `TelnetAdapter` (CLI state machine with GBK/UTF-8 support), and `SnmpAdapter` (UDP sysDescr probe).
  - Update `DeviceService.test_connection` to execute protocol-specific probes and accurately report reachability latency.
- **Web-PTY Terminal Boundary Protection**:
  - Restrict interactive Web-PTY WebSocket sessions (`/ws/v1/devices/{device_id}/terminal`) to CLI stream protocols (`ssh`, `telnet`). Reject non-CLI protocols with policy violation status and actionable diagnostic error messages.
- **Frontend Cockpit UI & Dynamic Parameters**:
  - In `ConnectionConfigView.vue` modal, add an interactive Protocol selection pill group with intelligent default port synchronization (`SSH: 22`, `NETCONF: 830`, `RESTCONF: 443`, `Vendor REST: 443`, `Telnet: 23`, `SNMP: 161`).
  - Render dynamic protocol-specific parameter cards (e.g., SSH password/key & enable secret; NETCONF transport & datastore; RESTCONF token & SSL skip toggle; Telnet plaintext warning & encoding; SNMP community).
  - Update the Connected Devices Table with glowing protocol badges and conditionally adapt the action buttons (hide or disable "Open Terminal" for non-CLI protocols).

## Capabilities

### Modified Capabilities

- `device-adapters-and-protocols`: Add multi-protocol dispatching in gateway, implement RESTCONF, Vendor REST API, NETCONF, Telnet, and SNMP adapters, support structured data extraction and protocol-specific health checks.
- `api-and-credential-service`: Extend device registration, update, query, and test-connection APIs to validate and persist `protocol` and `protocol_options`, and expand Vault credential models for tokens and community strings.
- `web-cockpit-frontend`: Upgrade Connection Configuration view (`ConnectionConfigView.vue`) with dynamic protocol-tailored parameter inputs, port auto-switching, table protocol badges, and conditional terminal action triggers.

## Impact

- **Database**: Adds indexed `protocol` column to `device_assets` table; existing records default to `"ssh"`.
- **API & Schemas**: Updates `DeviceCreateRequest`, `DeviceUpdateRequest`, `DeviceResponse`, and `DeviceCredentialsInput`.
- **Backend Dependencies**: Uses existing `httpx` and `asyncssh`; optional protocol modules handle missing optional dependencies gracefully.
- **Frontend**: Updates `src/frontend/src/types/models.ts`, `ConnectionConfigView.vue`, and i18n locales. Backward-compatible with existing SSH devices.
