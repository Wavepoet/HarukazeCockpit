# Tasks

## 1. Database Schema Migration

- [x] 1.1 Create Alembic migration revision script `add_protocol_to_device_assets` in `src/backend/alembic/versions/` adding `protocol VARCHAR(32) NOT NULL DEFAULT 'ssh'` and index `ix_device_assets_protocol` to table `device_assets`, verifying script syntax.
- [x] 1.2 Execute `alembic upgrade head` against PostgreSQL and verify the `protocol` column and index exist in `device_assets` using `check_db_connection` or table schema inspection.

## 2. Terminal Recording Path Resolution and Graceful Fallback

- [x] 2.1 Implement `find_project_recordings_root()` in `src/backend/app/terminal/session.py` supporting `HZ_DATA_RECORDINGS_DIR` env override, upward project tree traversal for `data/recordings`, and local fallback, verifying resolution returns an accessible path.
- [x] 2.2 Guard `recorder.start()` in `TerminalSession.start()` with a defensive try-except block, logging an informative warning and falling back to unrecorded mode (`self.recorder = None`) upon filesystem or permission errors, verifying the session continues without raising.
- [x] 2.3 Add unit and integration tests in `tests/test_terminal_websocket_api.py` testing unrecorded fallback on inaccessible directory and verifying bidirectional PTY WebSocket operation.

## 3. Frontend Terminal Connection Status & Error Resilience

- [x] 3.1 Update `src/frontend/src/views/WebPtyTerminalView.vue` to initialize `terminalClientStatus` to `"CONNECTING"`, dynamically update indicator styles (teal for CONNECTED, amber for CONNECTING, coral for DISCONNECTED), and display a disconnection banner on abnormal close.
- [x] 3.2 Run `npm run build` in `src/frontend` and verify error-free TypeScript compilation.

## 4. End-to-End Verification and Regression Testing

- [x] 4.1 Run the full backend test suite (`pytest tests/ -v`) and verify 100% passing tests.
- [x] 4.2 Test WebSocket interactive terminal connectivity against device #8 (Linuxbook1), verifying initial connection, remote shell banner, and keystroke echo.
