# Spec Delta: agent-execution-sandbox

## Purpose

Provides a hardware-isolated, air-gapped, read-only, and ephemeral multi-language code execution sandbox for AI agents to safely execute custom Python and Bash scripts without exposing the host platform to security breaches, resource exhaustion, or host corruption.

## ADDED Requirements

### Requirement: Role-Based Sandbox Image Profile Isolation
The system SHALL provide role-specific sandbox container image profiles (`hzrukaze-sandbox-base`, `hzrukaze-sandbox-network`, `hzrukaze-sandbox-server`) based on a minimal Linux rootfs that strictly strips all network utilities (`curl`, `wget`, `nc`, `ssh`, `socat`), removes privilege escalation tools (`sudo`, `su`), and executes under an unprivileged user (`sandbox`, UID 10001).

#### Scenario: Network Agent executes in network profile
- **WHEN** an AI Network Agent submits a script requiring subnet calculation or configuration parsing
- **THEN** the system executes the script inside `hzrukaze-sandbox-network` containing pre-installed network parsing packages (`netaddr`, `ciscoconfparse`, `textfsm`) without network access.

#### Scenario: Server Agent executes in server profile
- **WHEN** an AI Server Agent submits a script validating cron or systemd configuration templates
- **THEN** the system executes the script inside `hzrukaze-sandbox-server` containing system utilities (`jinja2`, `pyyaml`, `tomli`, `pydantic`) without network access.

### Requirement: Multi-Language Execution Drivers
The system SHALL support multiple scripting languages including Python 3.12 and Bash via unified execution drivers that wrap execution commands with non-interactive, unbuffered, and strict error-handling parameters.

#### Scenario: Python unbuffered script execution
- **WHEN** a Python script execution request is dispatched to the sandbox
- **THEN** the execution driver invokes `python3 -u` to capture output streams without stdout buffering.

#### Scenario: Bash non-interactive batch execution
- **WHEN** a Bash script execution request is dispatched to the sandbox
- **THEN** the execution driver invokes `bash --noprofile --norc -e -o pipefail` to prevent profile environment injection and abort on intermediate step failures.

### Requirement: Ephemeral Container Security Hardening
The sandbox manager SHALL enforce strict Linux container containment parameters for every execution run: `network_mode: "none"`, `read_only: true`, tmpfs memory-only mount on `/tmp` and `/workspace`, `cap_drop: ["ALL"]`, `security_opt: ["no-new-privileges:true"]`, `pids_limit: 50`, `mem_limit: "256m"`, `cpu_quota: 50000`, wall-clock timeout of 15 seconds, and `auto_remove: true`.

#### Scenario: Script attempts network connection or socket creation
- **WHEN** a running script inside the sandbox attempts to open a network socket or connect to an IP
- **THEN** the Linux network stack returns an immediate `Network is unreachable` error due to air-gapped `network_mode: "none"`.

#### Scenario: Script attempts filesystem tampering
- **WHEN** a script inside the sandbox attempts to write to `/etc`, `/usr`, or root `/`
- **THEN** the kernel rejects the write operation with `Read-only file system` error.

#### Scenario: Script attempts fork bomb or infinite loop
- **WHEN** a script spawns processes beyond 50 PIDs or runs longer than 15 seconds
- **THEN** the process limit rejects further fork calls and the manager terminates the container with SIGKILL upon timeout.

### Requirement: Self-Target Host Preservation Filter
The system SHALL dynamically resolve host loopback addresses (`127.0.0.1`, `::1`), all physical interface IPs, and Docker bridge gateway IPs, and SHALL unconditionally reject any execution or target referencing host IPs before container creation.

#### Scenario: AI script targets platform host loopback
- **WHEN** an execution request contains destination parameters pointing to host loopback or docker bridge gateway
- **THEN** the system aborts execution immediately with a `SelfTargetViolationError` and registers a critical security audit event.

### Requirement: Safe In-Memory I/O Streaming and Output Truncation
The system SHALL stream input payloads into the sandbox via memory stdin or tmpfs without host disk volume mounts, and SHALL truncate standard output and error buffers at 64KB.

#### Scenario: Script produces excessive log output
- **WHEN** an executed script prints output exceeding 64KB
- **THEN** the system captures the first 64KB, appends a `[TRUNCATED: OUTPUT_EXCEEDED_64KB]` notice, and safely returns the truncated payload without crashing backend memory.
