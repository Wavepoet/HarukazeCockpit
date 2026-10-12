# Proposal

## Why

When operators attempt to open the interactive Web-PTY terminal for managed devices (such as Linux hosts), the terminal client window appears but drops all keyboard keystrokes without producing any remote shell output. Backend telemetry confirms that interactive terminal sessions crash immediately upon WebSocket connection with `[Errno 13] Permission denied: '/data'` because `TerminalSessionManager` attempts to create `.cast` audit recordings in a hardcoded root filesystem path `/data/recordings`. Additionally, the PostgreSQL database is missing the schema migration for the `protocol` column on `device_assets`, threatening total API failure upon uvicorn restart.

## What Changes

- **Workspace-Aware Terminal Recordings Directory**: Update `TerminalSessionManager` to resolve the terminal recordings directory using workspace root detection (`<project_root>/data/recordings`), environment variable override (`HZ_DATA_RECORDINGS_DIR`), or local fallback, eliminating hardcoded root `/data` path assumptions.
- **Terminal Session Recorder Graceful Degradation**: Enhance `TerminalSession.start()` to catch recorder initialization errors (e.g. disk full, permission denied), logging an audible warning while allowing the interactive SSH PTY session to proceed in unrecorded mode instead of terminating the WebSocket and SSH connection.
- **Alembic Database Migration for Device Protocol**: Author and apply an Alembic migration script adding `protocol VARCHAR(32) NOT NULL DEFAULT 'ssh'` and its index to the `device_assets` table in PostgreSQL.
- **Frontend Terminal State and Disconnect Resilience**: Update `WebPtyTerminalView.vue` and `terminal-ws.ts` so that the connection status badge reflects actual WebSocket states (`CONNECTING`, `CONNECTED`, `DISCONNECTED`, `ERROR`), and displays an informative banner when the backend closes the connection.

## Capabilities

### Modified Capabilities
- `web-pty-terminal-interceptor`: Update session recording storage requirements to use workspace-relative/configurable paths and mandate graceful degradation on recording initialization failures.
- `database-persistence-and-models`: Ensure `DeviceAsset` schema includes `protocol` and enforce Alembic migration alignment.
- `web-cockpit-frontend`: Update terminal view requirements to provide accurate visual connection status feedback and error handling on WebSocket disconnects.

## Impact

- **Backend**: `src/backend/app/terminal/session.py`, `src/backend/app/terminal/recorder.py`, `src/backend/alembic/versions/`
- **Database**: PostgreSQL `device_assets` table schema updated with `protocol` column and index.
- **Frontend**: `src/frontend/src/views/WebPtyTerminalView.vue`, `src/frontend/src/api/terminal-ws.ts`
- **APIs**: No breaking API contract changes; all WebSocket and REST endpoints remain backward-compatible.
