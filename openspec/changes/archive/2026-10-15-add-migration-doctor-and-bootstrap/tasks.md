# Tasks

## 1. Implement Fast Migration Diagnostic Tool (doctor.sh)

- [x] 1.1 Create `doctor.sh` with pre-flight checks (OS/Arch, Docker daemon connectivity, Python/uv, Node/npm versions, `node_modules` presence, directory permissions, and port conflicts for 5432/8000/5173/8200/7233/8088) and verify `./doctor.sh` executes in < 1 second.
- [x] 1.2 Implement live smoke check mode in `doctor.sh --smoke` testing TCP/HTTP response for PostgreSQL, OpenBao, Temporal, FastAPI backend, and Vite frontend, and verify execution in < 2 seconds.
- [x] 1.3 Ensure `doctor.sh` is executable (`chmod +x doctor.sh`), handles timeouts safely, and returns POSIX exit code 0 on all checks passing or exit code 1 on required check failures.

## 2. Enhance Lifecycle Scripts with Self-Bootstrapping (start.sh & stop.sh)

- [x] 2.1 Update `start.sh` to add automated self-bootstrapping for clean machines (auto-installing `src/frontend/node_modules` if missing, pre-creating storage directories with permissions, and port collision pre-flight check).
- [x] 2.2 Ensure `start.sh` and `stop.sh` coordinate smoothly with clean termination and logging.

## 3. Verification & Documentation

- [x] 3.1 Execute `./doctor.sh` pre-flight diagnostic and verify zero errors in under 1 second.
- [x] 3.2 Execute `./doctor.sh --smoke` and verify all running services report healthy with latencies in under 2 seconds.
- [x] 3.3 Update README documentation with migration readiness check and zero-setup instructions.
