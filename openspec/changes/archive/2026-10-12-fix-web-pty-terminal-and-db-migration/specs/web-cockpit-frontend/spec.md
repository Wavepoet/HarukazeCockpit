# Spec Delta

## MODIFIED Requirements

### Requirement: Web-PTY Interactive Terminal with Live Defusal
The system SHALL integrate an interactive terminal powered by `@xterm/xterm` connected to `/ws/v1/devices/{device_id}/terminal`. The terminal SHALL support full-duplex character streaming, debounced window resize frames (`{"type": "resize", "cols": int, "rows": int}`), asciinema session recording indicators, and truthful reactive connection status indicators (`CONNECTING`, `CONNECTED`, `DISCONNECTED`). The UI SHALL present visual disconnection alerts if the connection drops unexpectedly. Upon receiving a blocked command defusal response from the server, the terminal SHALL immediately render a bright-red critical defusal warning banner and echo a remote `SIGINT` interruption.

#### Scenario: Intercepting dangerous command in terminal
- **WHEN** user types a blocked command such as `rm -rf /` or `write erase` and presses Enter in the terminal
- **THEN** the terminal displays a bold red `[hzrukaze Cockpit] CRITICAL DEFUSAL` warning banner, prevents command dispatch on the remote host, and echoes Ctrl+C without terminating the WebSocket session

#### Scenario: Resizing terminal window
- **WHEN** the browser window or terminal container is resized
- **THEN** the terminal fit addon recalculates columns and rows and transmits a JSON resize control frame over the WebSocket connection

#### Scenario: Truthful connection status and disconnect feedback
- **WHEN** the terminal WebSocket closes or encounters an unexpected connection termination
- **THEN** the status badge SHALL promptly transition to `DISCONNECTED` with a warning badge, preventing misleading `CONNECTED` status indicators while disconnected
