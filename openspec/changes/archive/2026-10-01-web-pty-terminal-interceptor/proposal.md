# Proposal: Interactive Web-PTY Terminal Gateway and Real-Time Command Interceptor (Part 5.2)

## Why

While non-interactive change execution (Part 5.1) is now governed by Temporal workflows and security pre-checks, operators frequently require interactive shell access to managed Linux hosts and network equipment for real-time troubleshooting, inspection, and ad-hoc maintenance.

In conventional terminal proxies and jump servers, typing is either passed blindly to target hosts—allowing catastrophic typos such as `rm -rf /` or `write erase` to execute before post-incident audit logs are written—or restricted to rigid non-interactive execution. Operators need a zero-latency, full-duplex interactive terminal gateway (Web-PTY) integrated directly with HarukazeCockpit's security rule engine that intercepts, parses, and defuses high-risk commands at the millisecond keystroke of the Enter key before execution on target devices.

## What Changes

- **Full-Duplex Web-PTY Gateway**: Implement `/ws/v1/devices/{device_id}/terminal` WebSocket endpoint bridging browser xterm.js terminals with asynchronous SSH sessions on Linux and network devices.
- **Interactive Line Buffer Parser**: Build an ANSI/VT100-aware character stream parser that tracks cursor position, handles Backspace (`\x7f`/`\x08`), `Ctrl+C` (`\x03`), `Ctrl+U` (`\x15`), arrow navigation, and line-wrapping to reconstruct complete command lines in real time.
- **Enter-Key Interception & Live Defusal**: Intercept Enter keystrokes (`\r`/`\n`) before forwarding to the target PTY; evaluate against `RuleEngine` in under 1ms:
  - **BLOCK**: Discard Enter, inject a `Ctrl+C` to cancel the remote line, emit bright-red ANSI warning banner to the terminal, and record a blocked audit event in PostgreSQL.
  - **REQUIRE_APPROVAL**: Suspend PTY input, notify the cockpit UI, and await operator approval signal before injecting the command.
  - **ALLOW**: Seamlessly flush the Enter keystroke to the target PTY for standard execution.
- **Window Resize & Terminal Protocol Control**: Support structured JSON control frames (`resize`, `ping`) alongside raw binary/text I/O to dynamically synchronize PTY rows and columns (`SIGWINCH`).
- **Session Audit Recording**: Stream terminal session input and output into structured audit events and asciinema v2 (`.cast`) formatted logs for playback and forensics.

## Capabilities

### New Capabilities
- `web-pty-terminal-interceptor`: WebSocket Web-PTY terminal gateway, interactive ANSI line buffer parsing, millisecond enter-key rule interception, live command defusal, window resizing, and asciinema session recording.

### Modified Capabilities
*(None. Existing REST APIs and batch run workflows in `api-and-credential-service` remain intact and uninhibited.)*

## Impact

- **Backend Modules**:
  - `src/backend/app/api/v1/pty.py`: WebSocket endpoint for interactive device terminals.
  - `src/backend/app/terminal/line_buffer.py`: Keystroke buffer parser and cursor state tracker.
  - `src/backend/app/terminal/interceptor.py`: Millisecond enter-key interception and rule evaluation bridge.
  - `src/backend/app/terminal/session.py`: Asynchronous PTY session lifecycle and transport manager.
  - `src/backend/app/terminal/recorder.py`: Asciinema v2 (`.cast`) session recorder and audit logger.
- **Dependencies**: Native AsyncSSH and FastAPI WebSockets (no new third-party heavy dependencies).
- **APIs**: New WebSocket endpoint `/ws/v1/devices/{device_id}/terminal`.
