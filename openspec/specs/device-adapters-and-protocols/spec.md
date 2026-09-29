# device-adapters-and-protocols Specification

## Purpose

Defines the multi-protocol agentless device adapter subsystem for hzrukazeCockpit, specifying unified execution contracts, Linux OpenSSH and zero-disk Python JSON pipeline, network device SSH AAA session management with Enable/Super privilege escalation, paging suppression, prompt detection, and raw session log persistence.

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
