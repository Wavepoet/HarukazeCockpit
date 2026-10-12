# Tasks

## 1. Database Model, Vault Schemas, and Service Layer

- [x] 1.1 Add `protocol` column (indexed, default `"ssh"`) to `DeviceAsset` model in `src/backend/app/models/device.py` and verify default value and index behavior via model unit tests.
- [x] 1.2 Extend `DeviceCredentialsInput`, `DeviceCreateRequest`, `DeviceUpdateRequest`, and `DeviceResponse` in `src/backend/app/schemas/device.py` to support `protocol`, `protocol_options`, `token`, `api_key`, and `community`, verifying validation rules via Pydantic schema tests.
- [x] 1.3 Update `DeviceService` in `src/backend/app/services/device_service.py` to persist `protocol` and `protocol_options` and delegate connection probes to protocol-specific adapters, verifying with unit tests in `tests/test_device_and_audit_api.py`.

## 2. Multi-Protocol Adapters and Dispatch Gateway

- [x] 2.1 Implement `RestconfAdapter` in `src/backend/app/adapters/restconf.py` with `check_alive`, HTTPS get/patch, and SSL verification bypass, verifying with mock HTTPS tests.
- [x] 2.2 Implement `VendorRestAdapter` in `src/backend/app/adapters/vendor_rest.py` supporting Arista eAPI and Cisco NX-API JSON-RPC schemas, verifying with JSON-RPC payload tests.
- [x] 2.3 Implement `NetconfAdapter` in `src/backend/app/adapters/netconf.py`, `TelnetAdapter` in `src/backend/app/adapters/telnet.py`, and `SnmpAdapter` in `src/backend/app/adapters/snmp.py`, verifying probe logic and charset handling.
- [x] 2.4 Update `DeviceAdapterGateway` in `src/backend/app/adapters/gateway.py` to resolve adapter class by `device.protocol`, verifying routing behavior via unit tests.
- [x] 2.5 Guard Web-PTY WebSocket endpoint in `src/backend/app/api/v1/pty.py` to reject non-CLI stream protocols, verifying rejection response with test cases.

## 3. Frontend Cockpit UI and Dynamic Parameter Adaptation

- [x] 3.1 Update TypeScript model definitions in `src/frontend/src/types/models.ts` with `ConnectionProtocol` and `protocol_options`, verifying frontend compilation with `npm run build`.
- [x] 3.2 Update `ConnectionConfigView.vue` with protocol pill selector, automatic port synchronization, and dynamic protocol parameter sub-panels (SSH, NETCONF, RESTCONF, Vendor REST, Telnet, SNMP), verifying form reactivity.
- [x] 3.3 Update Connected Devices Table in `ConnectionConfigView.vue` with protocol badges and conditional terminal launch actions, verifying visual rendering and button states.
- [x] 3.4 Update locale dictionaries in `src/frontend/src/i18n/index.ts` with protocol names, field labels, and security notes, verifying language switching between zh and en.

## 4. End-to-End Integration and Verification

- [x] 4.1 Create test suite `tests/test_device_adapters_multiprotocol.py` covering RESTCONF, eAPI, Telnet, and SNMP probe workflows, verifying all tests pass.
- [x] 4.2 Run full backend test suite (`pytest tests/ -v`) and verify zero regressions.
- [x] 4.3 Run frontend production build (`npm run build`) in `src/frontend` and verify error-free compilation.
