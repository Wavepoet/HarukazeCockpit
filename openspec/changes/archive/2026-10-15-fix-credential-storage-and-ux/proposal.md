# Proposal

## Why

Linux and network devices frequently experience connection failures due to credential loss ("掉密码") caused by two distinct architectural flaws:
1. The OpenBao container runs in `-dev` in-memory mode, wiping all stored credentials whenever Docker containers restart, recreate, or update.
2. The Web UI "Edit Device" dialog mistakenly sends an empty/partial credentials payload (`{ "username": "admin" }`) upon saving metadata changes, which causes the backend to purge the existing password from Vault.
3. The device creation dialog pre-fills default values for IP (`10.10.3.1`) and username (`admin`), forcing operators to manually backspace and delete them each time they register a new device, while also lacking an eye toggle to inspect typed passwords.

This change fixes credential persistence, prevents silent password deletion during metadata edits, and modernizes the device connection creation/editing user experience.

## What Changes

- **OpenBao Persistence & Reliability**:
  - Reconfigure OpenBao Docker Compose service to use durable file storage (`/bao/data`) via `bao.hcl` and manage unsealing/readiness in `start.sh`.
  - Introduce an encrypted credential fallback mechanism in PostgreSQL (`DeviceAsset.encrypted_credentials` with AES-256-GCM) so that even if OpenBao is cold-started or purged, credentials can automatically self-heal into Vault without manual re-entry.
- **Backend Credential Merge**:
  - Update `DeviceService.update_device` to perform an incremental merge on credentials: if new credentials are provided, existing Vault secrets are read and patched rather than blindly overwritten and deleted.
- **Frontend Form UX & Protection**:
  - In `ConnectionConfigView.vue`, initialize creation form fields (`ip`, `username`, `password`) as empty strings `""` with subtle, readable grey placeholder hints instead of pre-filled values.
  - Add interactive eye toggle icons (Show/Hide) for password, enable secret, and sensitive token input fields.
  - In edit mode, if the user leaves the password blank, prevent sending a credentials payload to the backend unless new authentication secrets were explicitly entered.

## Capabilities

### New Capabilities
*(None)*

### Modified Capabilities
- `api-and-credential-service`: Enhance device update and credential lifecycle to guarantee non-destructive credential merge, reliable storage persistence, and automated self-healing.
- `web-cockpit-frontend`: Improve Connection Config creation and editing UX with blank-by-default inputs, grey placeholders, password visibility toggles, and safe credential edit guards.

## Impact

- **Backend**:
  - `src/backend/app/services/device_service.py` (credential merge logic and self-healing)
  - `src/backend/app/models/device.py` (encrypted credential fallback support)
  - `src/backend/app/core/config.py` (AES key settings for credential defense-in-depth)
- **Infrastructure**:
  - `src/docker-compose/openbao/compose.yaml` (durable file backend instead of in-memory dev mode)
  - `src/docker-compose/openbao/bao.hcl`
  - `start.sh` (OpenBao initialization & unsealing verification)
- **Frontend**:
  - `src/frontend/src/views/ConnectionConfigView.vue` (input defaults, placeholder styling, eye toggle, edit submission guard)
- **API/Data Compatibility**: Non-breaking. Existing devices will seamlessly retain and back up their credentials.
