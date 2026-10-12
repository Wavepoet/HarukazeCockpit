# web-pty-terminal-interceptor Specification

## Purpose
Defines the full-duplex Web-PTY terminal gateway, interactive ANSI line buffer parser, millisecond enter-key rule interception and defusal, terminal window resizing, and asciinema session recording for hzrukazeCockpit.

## Requirements

### Requirement: Full-Duplex Web-PTY WebSocket Connection Management
The system SHALL provide a WebSocket endpoint at `/ws/v1/devices/{device_id}/terminal` to manage interactive terminal sessions. The system SHALL verify device existence, retrieve credentials just-in-time from OpenBao into transient memory, and establish an asynchronous SSH pseudoterminal session (with `xterm-256color` terminal type and configurable row/column dimensions). Upon connection termination, the system SHALL close remote SSH channels, clean up transient in-memory credentials, and persist session summary metadata.

#### Scenario: Connecting to an active Linux host terminal
- **WHEN** a client opens a WebSocket connection to `/ws/v1/devices/{device_id}/terminal` for a valid Linux device
- **THEN** the system validates device credentials, opens an interactive SSH PTY session, sends the initial terminal prompt banner to the client, and bridges bidirectional I/O

#### Scenario: Handling invalid or unreachable device
- **WHEN** a client initiates a WebSocket connection for a non-existent device ID or unreachable host
- **THEN** the system closes the WebSocket connection with code 1008 (Policy Violation) or 1011 (Internal Error) and a descriptive error reason

### Requirement: Interactive Character Stream and Line Buffer Parsing
The system SHALL maintain an active in-memory line buffer for each terminal session to reconstruct command semantics from raw keyboard input streams. The system SHALL pass standard printable characters to the remote host while appending to the line buffer, decrement the line buffer on Backspace (`\x7f` or `\x08`), clear the line buffer on `Ctrl+C` (`\x03`) or `Ctrl+U` (`\x15`), and parse ANSI cursor navigation sequences to maintain accurate command line context.

#### Scenario: Typing characters with backspace corrections
- **WHEN** an operator types `"rm -rf /tamp"`, presses Backspace 3 times (`\x7f\x7f\x7f`), and types `"mp"`
- **THEN** the line buffer accurately tracks the active command as `"rm -rf /tmp"` while forwarding individual keystrokes and backspaces to the remote PTY for normal echo

#### Scenario: User cancels input with Ctrl+C
- **WHEN** an operator types a partial command and presses `Ctrl+C` (`\x03`)
- **THEN** the system clears the active line buffer, forwards `\x03` to the remote PTY, and resets parsing state for the next command

### Requirement: Enter-Key Interception and Real-Time Command Defusal
The system SHALL intercept Enter keystrokes (`\r` or `\n`) before forwarding them to the remote PTY. The system SHALL extract the reconstructed command string from the line buffer and evaluate it against the active `RuleEngine`. If the verdict is `ALLOW`, the system SHALL forward the Enter character immediately. If the verdict is `BLOCK`, the system SHALL drop the Enter character, send `Ctrl+C` (`\x03`) to the remote PTY to cancel remote execution, inject a bright-red ANSI warning banner into the client's terminal output, and log a blocked command audit record in PostgreSQL.

#### Scenario: Allowing a safe command execution
- **WHEN** an operator enters `"uptime"` and presses Enter (`\r`)
- **THEN** the rule engine evaluates the command as `ALLOW` in less than 5ms, the system forwards `\r` to the target host PTY, and resets the line buffer for subsequent commands

#### Scenario: Intercepting and defusing a prohibited critical command
- **WHEN** an operator enters `"rm -rf /"` and presses Enter (`\r`)
- **THEN** the rule engine evaluates the command as `BLOCK`, the system drops the `\r`, sends `\x03` to the remote PTY, displays `"[hzrukaze Cockpit] CRITICAL SECURITY DEFUSAL: Command blocked by rule CMD-001"` in red on the terminal screen, and persists a blocked audit event in PostgreSQL

#### Scenario: Suspending terminal on approval required command
- **WHEN** an operator enters a command matched by a `REQUIRE_APPROVAL` rule (such as `"systemctl restart network"`) and presses Enter
- **THEN** the system suspends PTY input forwarding, emits an `approval_required` control message over WebSocket, and waits for operator sign-off before injecting the command to the host

### Requirement: Dynamic Terminal Window Resizing and Control Frames
The system SHALL support structured JSON control frames alongside raw binary/text terminal I/O over the WebSocket connection. The system SHALL recognize `{"type": "resize", "cols": int, "rows": int}` control frames and trigger terminal window size changes (`change_terminal_size` / `SIGWINCH`) on the underlying SSH PTY. The system SHALL also support `{"type": "ping"}` heartbeat frames and respond with `{"type": "pong"}`.

#### Scenario: Resizing browser window adjusts remote PTY
- **WHEN** the browser window geometry changes and client sends `{"type": "resize", "cols": 120, "rows": 40}`
- **THEN** the system executes `change_terminal_size(120, 40)` on the active AsyncSSH process, allowing remote applications (like `top`, `vim`, or `nano`) to re-render to the new dimensions

### Requirement: Full Session Audit and Asciinema Recording
The system SHALL record raw terminal session stream events (relative timestamp, event type `o`, and text payload) to a local asciinema v2 (`.cast`) session file located in a configured or auto-detected recordings directory (defaulting to the project's `data/recordings/` or environment variable `HZ_DATA_RECORDINGS_DIR`) for audit playback. If recording file creation or directory provisioning encounters a filesystem permission or I/O failure, the system SHALL log a descriptive warning and continue the interactive terminal session in unrecorded mode without crashing or terminating the remote connection. Upon normal completion of a recorded session, the recording file SHALL be closed, hashed with SHA-256, and referenced in the device session audit log.

#### Scenario: Recording an interactive session
- **WHEN** an interactive terminal session runs and terminates normally
- **THEN** the system writes a valid asciinema v2 `.cast` file containing the initial terminal header and timestamped output frames, closes the file, and links its path to the session audit record

#### Scenario: Graceful degradation when recordings directory is inaccessible
- **WHEN** an operator initiates an interactive terminal session but the recordings directory lacks write permissions or cannot be provisioned
- **THEN** the system logs a warning indicating recording unavailability, continues establishing the remote PTY and WebSocket session without exception, and allows full keyboard input and remote shell interaction
