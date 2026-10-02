# Tasks: Interactive Web-PTY Terminal Gateway and Real-Time Command Interceptor (Part 5.2)

## 1. Line Buffer Parser and ANSI Keystroke State Machine

- [x] 1.1 Implement `LineBufferParser` in `src/backend/app/terminal/line_buffer.py` tracking cursor position, character additions, Backspace (`\x7f`/`\x08`), `Ctrl+C` (`\x03`), `Ctrl+U` (`\x15`), and ANSI navigation escape sequences
- [x] 1.2 Implement unit tests in `tests/test_terminal_line_buffer.py` verifying character handling, backspace corrections, line clear, arrow key navigation, and Enter command extraction

## 2. Enter-Key Interception, Live Defusal, and Asciinema Session Recording

- [x] 2.1 Implement `TerminalInterceptor` in `src/backend/app/terminal/interceptor.py` integrating `RuleEngine` evaluation on Enter keystrokes, `Ctrl+C` remote shell cancellation on `BLOCK`, bright-red ANSI warning emission, and audit logging
- [x] 2.2 Implement `AsciinemaRecorder` in `src/backend/app/terminal/recorder.py` streaming timestamped session frames into asciinema v2 (`.cast`) format under `/data/recordings/`
- [x] 2.3 Implement unit tests in `tests/test_terminal_interceptor.py` covering ALLOW, BLOCK, REQUIRE_APPROVAL verdicts and asciinema recording output

## 3. PTY Session Manager and WebSocket Endpoint

- [x] 3.1 Implement `TerminalSessionManager` in `src/backend/app/terminal/session.py` orchestrating AsyncSSH PTY channel lifecycle, bidirectional I/O streams, and terminal resizing (`change_terminal_size`)
- [x] 3.2 Implement WebSocket endpoint `/ws/v1/devices/{device_id}/terminal` in `src/backend/app/api/v1/pty.py` validating device credentials from OpenBao and routing control/data frames
- [x] 3.3 Register `pty.router` in `src/backend/app/api/v1/router.py`

## 4. End-to-End WebSocket Testing and Verification

- [x] 4.1 Implement WebSocket integration tests in `tests/test_terminal_websocket_api.py` testing device auth, interactive echo, command defusal on BLOCK, and resize control frames
- [x] 4.2 Run full test suite (`pytest`) and `ruff` linting ensuring 100% pass rate with zero regressions across all 87 existing tests
- [x] 4.3 Append Part 5.2 completion details to `docs/markdown/项目制作与编写过程.md` strictly in append-only mode
