# Spec Delta

## MODIFIED Requirements

### Requirement: Full Session Audit and Asciinema Recording
The system SHALL record raw terminal session stream events (relative timestamp, event type `o`, and text payload) to a local asciinema v2 (`.cast`) session file located in a configured or auto-detected recordings directory (defaulting to the project's `data/recordings/` or environment variable `HZ_DATA_RECORDINGS_DIR`) for audit playback. If recording file creation or directory provisioning encounters a filesystem permission or I/O failure, the system SHALL log a descriptive warning and continue the interactive terminal session in unrecorded mode without crashing or terminating the remote connection. Upon normal completion of a recorded session, the recording file SHALL be closed, hashed with SHA-256, and referenced in the device session audit log.

#### Scenario: Recording an interactive session
- **WHEN** an interactive terminal session runs and terminates normally
- **THEN** the system writes a valid asciinema v2 `.cast` file containing the initial terminal header and timestamped output frames, closes the file, and links its path to the session audit record

#### Scenario: Graceful degradation when recordings directory is inaccessible
- **WHEN** an operator initiates an interactive terminal session but the recordings directory lacks write permissions or cannot be provisioned
- **THEN** the system logs a warning indicating recording unavailability, continues establishing the remote PTY and WebSocket session without exception, and allows full keyboard input and remote shell interaction
