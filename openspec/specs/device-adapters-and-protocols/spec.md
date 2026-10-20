# device-adapters-and-protocols Specification

## Purpose

Defines the multi-protocol agentless device adapter subsystem for HarukazeCockpit, specifying unified execution contracts, Linux OpenSSH and zero-disk Python JSON pipeline, network device SSH AAA session management with Enable/Super privilege escalation, paging suppression, prompt detection, and raw session log persistence.

## Requirements

### Requirement: Standardized Device Execution Contract and Result Model
The device adapter subsystem SHALL define an asynchronous abstract interface `BaseDeviceAdapter` and an immutable result model `ExecutionResult` exposing execution status (`success`, `failed`, `timeout`), clean standard output, standard error, exit code, execution duration in milliseconds, optional structured JSON payload, and raw session log file path.

#### Scenario: Normalized execution result format
- **WHEN** any device adapter completes a command execution or pipeline run
- **THEN** it SHALL return an `ExecutionResult` instance containing normalized text streams, accurate duration, and a link to the persistent raw log file.

### Requirement: Native Linux SSH Adapter and Clean Text Extraction
The system SHALL provide an asynchronous Linux adapter utilizing native OpenSSH to execute commands over non-interactive exec channels and interactive PTY sessions, stripping ANSI color and cursor control sequences to yield clean human- and machine-readable text.

#### Scenario: Command execution and ANSI stripping
- **WHEN** a command is executed on a Linux host returning colored or formatted terminal output
- **THEN** the adapter SHALL capture the output, strip all ANSI escape sequences, separate stdout and stderr, and return the exact integer exit status.

#### Scenario: Non-zero exit code detection
- **WHEN** a Linux command terminates with a non-zero exit code
- **THEN** the adapter SHALL record the exit status code without raising an unhandled exception and populate the stderr stream.

### Requirement: Zero-Disk Python JSON-stdio Memory Pipeline for Linux
The Linux adapter SHALL support a zero-disk execution mode that streams compact Python code into the target host's standard Python 3 interpreter via SSH stdin and captures the parsed JSON output from stdout without creating temporary script files on the target disk.

#### Scenario: Structured facts extraction via Python pipeline
- **WHEN** a structured query or fact collection payload is dispatched to a Linux device
- **THEN** the adapter SHALL execute the payload directly in memory via `python3 -` and return parsed dictionary data in `ExecutionResult.structured_data`.

### Requirement: Network Device SSH AAA Session and Privilege Escalation
The system SHALL provide a network device adapter supporting AAA authentication and an automated privilege escalation state machine that detects unprivileged prompts (`>`, `<`) and executes `enable` or `super` commands with secure credential injection to reach privileged mode (`#`, `]`).

#### Scenario: Automatic Enable privilege escalation
- **WHEN** the network adapter connects to a switch that starts in unprivileged mode
- **THEN** it SHALL detect the initial prompt, send the escalation command, inject the enable secret upon password prompt, and confirm transition to privileged mode before executing payload commands.

#### Scenario: Automatic paging suppression on session start
- **WHEN** a network device session is established
- **THEN** the adapter SHALL automatically send vendor-specific terminal length configuration (`terminal length 0` or `screen-length 0 temporary`) to prevent output pagination pauses.

### Requirement: Network Prompt Detection and Timeout Safeguard
The network device adapter SHALL dynamically detect vendor-specific prompt patterns to recognize command completion and SHALL enforce a configurable timeout safeguard to interrupt hanging sessions when unhandled prompts occur.

#### Scenario: Detecting execution completion via privileged prompt
- **WHEN** a network command is dispatched
- **THEN** the adapter SHALL buffer incoming output until the privileged prompt reappears and return the clean output excluding the echoed command line.

#### Scenario: Timeout abort on unexpected interactive prompt
- **WHEN** a command prompts for unexpected interactive confirmation and does not return the prompt within the timeout duration
- **THEN** the adapter SHALL abort the wait and return a timeout status result.

### Requirement: Raw Session Logging and TACACS+ Audit Alignment
The device adapter gateway SHALL persist all raw incoming and outgoing session bytes into structured log files under `data/logs/{device_id}/{run_id}.log` with millisecond timestamps and session trace metadata compatible with external TACACS+ accounting logs.

#### Scenario: Raw interaction log file creation
- **WHEN** any command or interactive session is executed against a managed asset
- **THEN** the gateway SHALL write the complete, unstripped byte stream to disk under `data/logs/` and link the path in the execution result for audit verification.

### Requirement: Pre-Execution Security Rule Interception Hook
The device adapter gateway SHALL evaluate all commands against the active security rule engine before opening or dispatching to underlying adapters, halting prohibited commands immediately and raising approval interrupts for sensitive operations.

#### Scenario: Prohibited command execution blocked
- **WHEN** a command matching an enabled `BLOCK` rule is dispatched via `DeviceAdapterGateway.execute_command`
- **THEN** the gateway SHALL abort execution, record a blocked audit record, and raise `SecurityBlockError` without communicating with the target device.

#### Scenario: Sensitive command requires approval interrupt
- **WHEN** a command matching an enabled `REQUIRE_APPROVAL` rule is dispatched
- **THEN** the gateway SHALL interrupt execution, generate approval ticket context, and raise `ApprovalRequiredError` to facilitate workflow suspension.

#### Scenario: Authorized command proceeds to execution
- **WHEN** a command evaluates to `ALLOW` (or falls through under default permissive mode)
- **THEN** the gateway SHALL proceed with normal adapter resolution, connection establishment, command dispatch, and session logging.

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
