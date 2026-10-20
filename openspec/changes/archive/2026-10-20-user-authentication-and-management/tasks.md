# Tasks

## 1. Backend Persistence and Core Security Utilities

- [x] 1.1 Add required crypto and auth dependencies (`passlib[bcrypt]`, `bcrypt`, `pyjwt`) in `pyproject.toml` and verify `uv lock` / dependency resolution succeeds
- [x] 1.2 Implement SQLAlchemy models `User` and `SystemSetting` in `src/backend/app/models/user.py` and register them in `src/backend/app/models/__init__.py`
- [x] 1.3 Create and execute Alembic migration script to create `users` and `system_settings` tables, verifying migration upgrades cleanly against test/local SQLite/PostgreSQL
- [x] 1.4 Implement password hashing, validation against `PASSWORD_COMPLEXITY_REGEX`, and JWT token generation/decoding functions in `src/backend/app/core/auth_security.py` with unit tests verifying complexity rule compliance and token expiration defaults

## 2. Startup Bootstrapping and Offline Admin CLI

- [x] 2.1 Implement initial admin user bootstrap logic in `src/backend/app/main.py` lifespan using `INITIAL_ADMIN_USERNAME` and `INITIAL_ADMIN_PASSWORD` (no-op if admin already exists) and verify with tests
- [x] 2.2 Create offline CLI command script `src/backend/app/cli/reset_admin.py` allowing command-line password reset and verify script execution against a test database

## 3. Authentication & User Management API Endpoints

- [x] 3.1 Implement Pydantic schemas in `src/backend/app/schemas/user.py` for Login, UserCreate, UserResponse, PasswordUpdate, and SecuritySettings
- [x] 3.2 Implement authentication endpoints in `src/backend/app/api/v1/auth.py` (`POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `PUT /api/v1/auth/me/password`) respecting the `allow_user_password_change` setting
- [x] 3.3 Implement admin user management CRUD endpoints in `src/backend/app/api/v1/users.py` (`GET /api/v1/users`, `POST /api/v1/users`, `DELETE /api/v1/users/{id}`, `PUT /api/v1/users/{id}/password`) and dynamic security setting endpoints (`GET / PUT /api/v1/settings/security`)
- [x] 3.4 Wire routes into `api_router` and verify endpoints with integration tests in `tests/test_auth_and_user_api.py`

## 4. API & WebSocket Authentication Middleware/Guard

- [x] 4.1 Implement `get_current_active_user` and `require_admin` FastAPI dependencies enforcing Bearer token validation and user active status
- [x] 4.2 Apply authentication dependencies across existing API routes with whitelist for `/auth/login`, `/health`, and docs, verifying unauthenticated calls return 401
- [x] 4.3 Update WebPTY WebSocket endpoint in `src/backend/app/api/v1/pty.py` to validate token query parameter on connect, verifying unauthenticated sockets are closed with code 4001

## 5. Frontend State, Route Guard, and Red-Theme Login View

- [x] 5.1 Create Pinia `authStore` in `src/frontend/src/stores/authStore.ts` managing token, user profile, and login/logout state with localStorage persistence
- [x] 5.2 Configure Axios request interceptor to inject `Authorization: Bearer <token>` and response interceptor to handle 401 redirects to `/login`
- [x] 5.3 Configure Vue Router navigation guard in `src/frontend/src/router/index.ts` to redirect unauthenticated navigation to `/login?redirect=...`
- [x] 5.4 Implement `src/frontend/src/views/LoginView.vue` with fixed deep-red theme, centered layout, `HarukazeCockpit.svg` logo, masked password toggle, and no registration options

## 6. Frontend Settings Account Management Panel

- [x] 6.1 Add "账号管理" tab to `src/frontend/src/views/SettingsView.vue` visible only to `admin` role, displaying user list table, create user dialog, and reset password dialog
- [x] 6.2 Add dynamic toggle for "允许普通用户修改密码" in admin settings and implement self-service password change card in profile/settings when allowed
- [x] 6.3 Test full end-to-end flow: admin bootstrap, login via Web, creating operator, operator login, PTY connection with token, and password policy toggling
