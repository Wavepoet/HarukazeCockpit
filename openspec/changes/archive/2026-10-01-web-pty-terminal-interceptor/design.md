# Design: Interactive Web-PTY Terminal Gateway and Real-Time Command Interceptor (Part 5.2)

## Context

The backend already features asynchronous SSH adapters for Linux (`LinuxSSHAdapter` via `asyncssh`) and network devices (`NetworkDeviceAdapter` with vendor dialects). In addition, Part 3 implemented the in-memory compiled `RuleEngine` capable of sub-millisecond AST and regex rule matching, and Part 5.1 implemented CQRS projections and audit persistence.

Currently, command execution is exclusively batch-oriented via the execution proxy (`POST /api/v1/devices/{id}/execute`) and Temporal workflows (`POST /api/v1/runs`). To provide interactive troubleshooting capabilities, this design introduces a streaming WebSocket gateway with real-time keystroke tracking and pre-execution command interception.

## Goals / Non-Goals

**Goals:**
- Provide full-duplex, low-latency WebSocket communication between browser-based xterm.js clients and target device SSH pseudoterminals.
- Reconstruct complete command lines in real time from raw character and escape sequence streams via a dedicated `LineBufferParser`.
- Intercept the Enter keystroke (`\r` / `\n`) in real time, evaluate candidate commands against `RuleEngine`, and immediately defuse `BLOCK` actions prior to remote dispatch.
- Enable dynamic terminal geometry synchronization (resizing `cols` and `rows`) through structured JSON control frames.
- Stream session I/O into standard asciinema v2 (`.cast`) format on disk with zero external daemon dependencies.

**Non-Goals:**
- Frontend xterm.js UI components and canvas styling (deferred to Part 6 Web HUD).
- Multi-operator collaborative terminal multiplexing / pairing sessions.
- In-terminal graphical file transfer protocols (ZMODEM / rz/sz).

## Decisions

### 1. Protocol Architecture: Multiplexed WebSocket Framing
- **Choice**: Allow WebSocket frames to carry either raw terminal characters (text/bytes) or JSON control envelopes prefixed by a control signature or parsed as JSON.
- **Envelope Structure**:
  ```json
  {"type": "resize", "cols": 120, "rows": 40}
  {"type": "ping"}
  ```
- **Rationale**: Keeps the wire protocol simple and fully compatible with standard xterm.js `attachAddon`, without requiring separate HTTP sidecar APIs for window resizing.
- **Alternatives Considered**:
  - Separate REST API for resize (`POST /api/v1/pty/{id}/resize`): Introduces network race conditions between fast window dragging and terminal keystrokes.
  - Custom binary protocol: Harder to debug and unnecessarily complex for simple control signals.

### 2. Enter-Key Interception & Active Defusal Architecture
- **Choice**: Keystrokes are buffered and passed transparently to remote SSH PTY for normal echo, *except* Enter (`\r` or `\n`). When Enter is detected:
  1. Forwarding of the Enter byte to the target host is held.
  2. The reconstructed command line is extracted from `LineBufferParser`.
  3. `RuleEngine.evaluate(command, category, platform)` is invoked in memory (<1ms latency).
  4. If `VerdictAction.ALLOW`: The held Enter byte is immediately written to the SSH stdin.
  5. If `VerdictAction.BLOCK`:
     - The held Enter is dropped.
     - A cancel byte (`\x03` / `Ctrl+C`) is sent to the target host to clear the remote shell buffer.
     - A bright-red ANSI warning banner (`\r\n\x1b[1;31m[hzrukaze Cockpit] CRITICAL SECURITY DEFUSAL: ...\x1b[0m\r\n`) is written back to the WebSocket client.
     - A blocked audit record is written to PostgreSQL via `AuditService`.
  6. If `VerdictAction.REQUIRE_APPROVAL`:
     - Input stream is paused.
     - A control message `{"type": "approval_required", "command": ...}` is emitted.
- **Rationale**: Eliminates race conditions where destructive commands reach the shell before audit logic can react, while keeping typing latency imperceptible.
- **Alternatives Considered**:
  - Pure post-execution terminal snooping: Useless against irreversible destructive commands (`rm -rf /` or `write erase`).
  - Client-side browser regex blocking: Vulnerable to client tampering and bypass.

### 3. Line Buffer State Machine
- **Choice**: A dedicated `LineBufferParser` tracks cursor column index and buffer contents:
  - Printable ASCII (32-126) and UTF-8 characters: Insert at current cursor position.
  - Backspace (`\x7f` or `\x08`): Remove character preceding cursor.
  - `Ctrl+C` (`\x03`): Clear buffer and reset cursor to 0.
  - `Ctrl+U` (`\x15`): Delete from cursor to start of line.
  - ANSI Escape Sequences (`\x1b[C`, `\x1b[D`): Shift cursor position.
  - Enter (`\r` or `\n`): Yield complete command string and reset line buffer.
- **Rationale**: Balances parsing accuracy with zero overhead.

### 4. Asciinema v2 (`.cast`) Recorder
- **Choice**: Append-only local file stream under `/data/recordings/{session_id}.cast`:
  - Header: `{"version": 2, "width": 80, "height": 24, "timestamp": 1727780000, "title": "hzrukaze-pty-audit"}\n`
  - Event lines: `[0.124567, "o", "root@node:~# "]\n`
- **Rationale**: Universally supported by open-source players (`asciinema-player`), human-readable, and highly compressible.

## Risks / Trade-offs

- **[Risk: Complex shell multi-line editing or history recall drifting line buffer]**  
  → *Mitigation*: The interceptor analyzes the immediate active line. If the user invokes history via up-arrow (`\x1b[A`), the parser resets and captures the echoed line from the remote host or applies heuristics.
- **[Risk: High-throughput terminal bursts (e.g. `cat /dev/urandom` or large logs) overflowing WebSocket]**  
  → *Mitigation*: Use asyncio stream backpressure with buffer chunking (64KB chunks) and pause reading when the client WebSocket buffer backs up.
- **[Risk: Dangling SSH connections when browser closes abruptly]**  
  → *Mitigation*: Ping/pong heartbeats every 15s. If a connection drops, the cleanup handler terminates the child AsyncSSH process and closes OpenBao credential references within 5s.
