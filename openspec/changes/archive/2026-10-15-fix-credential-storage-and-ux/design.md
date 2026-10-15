# Design

## Context

See `proposal.md - Why` for the core problem statement.
Currently, `hzrukaze-openbao` executes `server -dev`, which stores all secrets in RAM and wipes everything on container restart. Simultaneously, the frontend `ConnectionConfigView.vue` initializes device input values with static strings (`"10.10.3.1"` and `"admin"`), and on edit submissions, transmits empty password payloads that trigger backend `DeviceService.update_device` to overwrite and delete existing Vault secrets.

## Goals / Non-Goals

**Goals:**
- Provide zero-loss credential persistence across Docker container restarts, service rebuilds, and host reboots.
- Provide automated credential self-healing by utilizing an AES-256-GCM encrypted backup in PostgreSQL.
- Perform non-destructive partial credential updates in `DeviceService.update_device` (merge patch).
- Deliver a clean connection creation experience where inputs are empty by default, guided by clear grey placeholders, with no manual backspacing required.
- Add an interactive eye toggle on password fields to switch between masked ciphertext and readable plaintext.
- Ensure the edit modal never sends empty password payloads that could accidentally clear stored credentials.

**Non-Goals:**
- Altering the default protocol (`ssh`), default port (`22`), or default asset type (`network`).
- Exposing plaintext passwords in `GET /devices` or API responses.

## Decisions

### Decision 1: Hybrid Credential Durability (OpenBao File Storage + PostgreSQL AES-256-GCM Backup)
- **Rationale**: While OpenBao is ideal for centralized zero-trust access control and just-in-time retrieval, relying strictly on an external container without a backup leaves the application fragile during local development resets.
- **Implementation**:
  1. OpenBao configuration: Update `src/docker-compose/openbao/compose.yaml` and `bao.hcl` to use persistent file storage (`storage "file" { path = "/bao/data" }`). In `start.sh`, automatically initialize and unseal OpenBao using a locally secured unseal key file if sealed.
  2. Database defense-in-depth: Add an `encrypted_credentials` column (Text) to `DeviceAsset`. When writing credentials, encrypt the dictionary using AES-256-GCM with a secret key derived from `settings.POSTGRES_PASSWORD` or `settings.SECRET_KEY`. When `read_credentials` encounters a Vault 404, automatically re-hydrate the secret into OpenBao from the encrypted database backup and proceed seamlessly.
- **Alternatives Considered**:
  - *Pure OpenBao only*: A single `docker compose down -v` or volume corruption completely wipes all managed device passwords.
  - *Pure DB encryption only*: Violates the architecture's zero-trust OpenBao specification and audit posture.

### Decision 2: Backend Non-Destructive Credential Merge in `DeviceService.update_device`
- **Rationale**: Operators frequently update only metadata (e.g., tags, collector templates, IP) or rotate a single credential field (e.g., password without changing username).
- **Implementation**:
  - In `DeviceService.update_device`, when `credentials` is passed:
    1. First attempt to read the existing credentials from Vault (or fallback DB backup).
    2. Merge incoming non-None, non-empty fields over the existing credential dictionary.
    3. Write the merged result back to Vault (and update the encrypted DB backup).
    4. If `credentials` is `None` or an empty dictionary, leave the existing Vault secrets completely untouched.

### Decision 3: Clean-Slate Form State & Visual Password Visibility Toggle
- **Rationale**: Pre-filled strings in `v-model` require tedious manual deletion. Clear placeholders inform the operator without cluttering the input buffer. Password visibility toggles prevent typos in complex device passwords.
- **Implementation**:
  - In `openCreateModal()`:
    - Set `ip: ""`, `username: ""`, `password: ""`, `enable_secret: ""`, `private_key: ""`.
    - Template inputs use `placeholder="如：192.168.1.100"`, `placeholder="如：root 或 admin"`, and `placeholder="••••••••"`.
  - Add reactive visibility state `showPassword = ref(false)` and `showEnableSecret = ref(false)`.
  - Render a clickable SVG eye toggle button within the password input wrapper. When clicked, toggle the input `type` between `"password"` and `"text"`.

### Decision 4: Safe Edit Submission Protocol in `ConnectionConfigView.vue`
- **Rationale**: The edit modal must never inadvertently wipe a password because an operator did not re-type it.
- **Implementation**:
  - In `handleSaveDevice()` during `modalMode === 'edit'`:
    - Only construct and attach `payload.credentials` if `newDevice.value.password.trim()` or `newDevice.value.private_key.trim()` or `newDevice.value.token.trim()` has non-empty input.
    - If the password fields are left blank, strictly omit `credentials` from the `PATCH` payload so backend does not touch the Vault secret.

## Risks / Trade-offs

- **[Risk]** OpenBao file storage requires unsealing on restart.
  - **Mitigation**: `start.sh` contains an automated unseal check loop using the locally persisted master key. Even if unsealing fails or container volume is removed, the AES-256 DB backup auto-heals into OpenBao as soon as it re-initializes.
- **[Risk]** Existing devices that currently have missing secrets due to previous in-memory wipes.
  - **Mitigation**: The system gracefully reports "Secret not found; please enter credentials in Edit modal" instead of crashing, allowing one-time re-entry that will now permanently persist.

## Migration Plan

1. Update `compose.yaml` / `bao.hcl` for OpenBao file backend.
2. Update `start.sh` with automated OpenBao initialization and unseal verification.
3. Add Alembic migration for `encrypted_credentials` on `device_assets` table (nullable).
4. Update `DeviceService` with merge logic and auto-recovery.
5. Update `ConnectionConfigView.vue` with blank defaults, placeholders, eye toggle, and safe edit payload logic.
