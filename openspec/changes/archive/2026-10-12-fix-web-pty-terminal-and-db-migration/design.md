# Design

## Context

See `proposal.md` for problem background. Currently, `TerminalSessionManager` hardcodes `recordings_dir = "/data/recordings"`, assuming a container root environment. When executed on host developer environments or non-root deployments, creating this path causes `[Errno 13] Permission denied: '/data'`, terminating the entire interactive PTY session on startup. Concurrently, the `device_assets` table in PostgreSQL is missing the `protocol` column introduced in the multi-protocol change, causing queries to fail as soon as the backend process restarts.

## Goals / Non-Goals

**Goals:**
- Provide dynamic, cross-environment path discovery for terminal `.cast` recordings matching existing project logging conventions (`data/recordings`).
- Ensure robust soft degradation for session auditing: if recording creation fails for any reason, the interactive shell session MUST proceed smoothly without dropping keystrokes or closing the WebSocket.
- Align the live PostgreSQL database schema with the `DeviceAsset` ORM model through an official versioned Alembic migration.
- Improve frontend terminal connection state feedback and disconnect awareness.

**Non-Goals:**
- Re-architecting the AsyncSSH PTY engine or security rule interception pipeline.
- Modifying recording format or storage engine (retains asciinema v2 format).

## Decisions

### 1. Project-Aware Recordings Path Discovery
- **Decision**: Introduce `find_project_recordings_root()` in `src/backend/app/terminal/session.py`. It checks `HZ_DATA_RECORDINGS_DIR` env var, searches upwards for the project `data/` directory, and falls back to `Path.cwd() / "data" / "recordings"`.
- **Alternatives Considered**:
  - *Hardcoding relative path `"data/recordings"`*: Fragile when the working directory differs (e.g., tests running from subdirectories or root).
  - *Disabling recordings by default*: Would violate audit and forensic requirements in production environments.

### 2. Resilient Fallback on Recorder Initialization Failure
- **Decision**: In `TerminalSession.start()`, enclose `self.recorder.start()` in a `try...except Exception:` block. If directory creation or file open fails, log a warning, set `self.recorder = None`, and continue creating the SSH process and bridging the WebSocket.
- **Alternatives Considered**:
  - *Strict fail-closed security policy*: Prevents any SSH access if audit logging cannot write to disk. Rejected for interactive developer ergonomics and cockpit availability.

### 3. Alembic Migration for `protocol` Column
- **Decision**: Create a new Alembic migration revision chained to `978ec1833a7e` adding `protocol VARCHAR(32) NOT NULL DEFAULT 'ssh'` and an index on `device_assets.protocol`. Execute `alembic upgrade head`.
- **Alternatives Considered**:
  - *Raw manual SQL `ALTER TABLE`*: Breaks database migration continuity and causes Alembic drift across environments.

### 4. Reactive Frontend Terminal Connection State
- **Decision**: Initialize `terminalClientStatus` to `"CONNECTING"`, dynamically update styling between teal (connected), amber (connecting), and coral (disconnected), and log disconnection events.
- **Alternatives Considered**:
  - *Auto-reconnect loop on error*: Might cause rapid reconnect thrashing if credentials or network are genuinely failing. A clear disconnected banner and manual reconnect button is safer.

## Risks / Trade-offs

- **[Unrecorded Session Risk]**: If permissions fail, the session proceeds without a `.cast` file.
  → *Mitigation*: Log a prominent warning and record standard audit log entry with `log_file_path=None`.
- **[Database Migration Downtime]**: Adding a column with a default value to `device_assets`.
  → *Mitigation*: PostgreSQL 11+ supports instant `ADD COLUMN ... DEFAULT` without table rewrites; non-blocking operation.
