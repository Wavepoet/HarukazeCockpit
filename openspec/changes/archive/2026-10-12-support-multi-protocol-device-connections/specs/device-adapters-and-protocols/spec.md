# Spec Delta

## ADDED Requirements

### Requirement: Multi-Protocol Dispatching and Extensible Device Adapters
The device adapter gateway SHALL dispatch connection and execution requests based on the device asset's configured `protocol` (`ssh`, `netconf`, `restconf`, `vendor_api`, `telnet`, `snmp`). The gateway SHALL resolve the appropriate adapter class implementing `BaseDeviceAdapter`, extract protocol-specific parameters from `extra_metadata.protocol_options`, and instantiate the adapter with the correct host, port, credentials, and transport settings.

#### Scenario: Routing to RESTCONF adapter by protocol
- **WHEN** a command or query is dispatched to a device asset configured with `protocol: "restconf"`
- **THEN** the gateway SHALL instantiate `RestconfAdapter` using the device's management IP, port (default 443), and protocol options without attempting an SSH handshake.

#### Scenario: Fallback to SSH category dispatch for default protocol
- **WHEN** a command is dispatched to an asset configured with `protocol: "ssh"` (or unspecified)
- **THEN** the gateway SHALL resolve `LinuxSSHAdapter` for server platforms or `NetworkSSHAdapter` for network platforms.

### Requirement: RESTCONF and Vendor REST API Execution Adapters
The system SHALL provide asynchronous HTTP-based adapters (`RestconfAdapter` and `VendorRestAdapter`) for modern network equipment. The adapters SHALL support HTTP and HTTPS transports, configurable TLS verification bypass for self-signed certificates, Basic Auth, Bearer Token, and API Key authentication headers. Command and RPC queries SHALL return normalized `ExecutionResult` containing raw HTTP payloads and parsed JSON dictionaries in `structured_data`.

#### Scenario: Querying YANG datastore via RESTCONF
- **WHEN** an operator or workflow queries a device via `RestconfAdapter`
- **THEN** the adapter SHALL dispatch an asynchronous HTTPS request to the configured base path with appropriate headers, parse the JSON response body into `ExecutionResult.structured_data`, and record request/response headers in raw session logs.

#### Scenario: Executing structured command via Vendor REST JSON-RPC
- **WHEN** a CLI inspection command is dispatched to an Arista or Cisco device via `VendorRestAdapter`
- **THEN** the adapter SHALL encapsulate the command in the vendor's JSON-RPC schema, post to the device's API endpoint, and populate `ExecutionResult.structured_data` with the vendor's structured response.

### Requirement: Telnet CLI Adapter and Character Set Transcoding
The system SHALL provide a Telnet adapter for legacy network equipment that cannot support SSH. The adapter SHALL implement an interactive prompt state machine, automated paging suppression, Enable privilege escalation, and character set decoding supporting both UTF-8 and GBK/GB2312 to eliminate encoding corruption on legacy devices.

#### Scenario: Connecting to legacy switch via Telnet with Enable escalation
- **WHEN** a command is dispatched to a switch configured with `protocol: "telnet"`
- **THEN** the adapter SHALL open a TCP Telnet session, handle login and password prompts, detect unprivileged prompts (`>`), send `enable` with the enable secret, confirm privileged state (`#`), execute the command, and strip terminal escape sequences.

### Requirement: Lightweight SNMP Probe Adapter
The system SHALL provide an asynchronous SNMP adapter supporting SNMPv2c and SNMPv3 to perform non-intrusive connectivity checks and system description OID queries (`sysDescr.0`, `sysUpTime.0`).

#### Scenario: Probing alive state via SNMPv2c community string
- **WHEN** a connection test is triggered on a device configured with `protocol: "snmp"` and community string `"public"`
- **THEN** the adapter SHALL dispatch a UDP probe for `sysDescr.0`, verify the response, calculate latency in milliseconds, and report the device status as online.
