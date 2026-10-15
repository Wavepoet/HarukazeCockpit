# Tasks

## 1. Infrastructure & OpenBao Durability

- [x] 1.1 Update `src/docker-compose/openbao/compose.yaml` and `bao.hcl` to use file storage backend (`/bao/data`) instead of in-memory dev mode, and verify file storage mapping exists
- [x] 1.2 Update `start.sh` and `stop.sh` to check OpenBao initialization and health, automatically managing unseal status on startup using a local protected key file

## 2. Backend Credential Merge & Database Self-Healing

- [x] 2.1 Add `encrypted_credentials` (nullable Text) to `DeviceAsset` model and generate/run Alembic migration
- [x] 2.2 Add AES-256-GCM encryption/decryption utility using project secret key in `app.core`
- [x] 2.3 Update `DeviceService.create_device` and `update_device` to store encrypted backup in PostgreSQL and perform non-destructive partial merge on existing OpenBao credentials
- [x] 2.4 Update `DeviceService` credential resolution in `test_connection` and `execute_command` to auto-rehydrate OpenBao from the encrypted DB backup if Vault returns 404

## 3. Frontend Form UX & Safe Edit Guard

- [x] 3.1 Update `ConnectionConfigView.vue` creation modal initialization to start with clean empty strings (`ip: ""`, `username: ""`, `password: ""`) and add clear grey placeholder text
- [x] 3.2 Add eye toggle icon buttons adjacent to password, enable secret, and token inputs in `ConnectionConfigView.vue` to dynamically switch input visibility
- [x] 3.3 Update `ConnectionConfigView.vue` edit submission logic to omit the `credentials` field unless the operator has actively entered a new password or secret

## 4. Verification & Validation

- [x] 4.1 Execute pytest test suite in `tests/test_device_service.py` to verify credential merge and self-healing behavior
- [x] 4.2 Verify frontend build via `npm run build` in `src/frontend` with zero TypeScript errors
- [x] 4.3 Test end-to-end device registration, edit without password change, and connection probing across container restarts
