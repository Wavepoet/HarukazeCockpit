# user-authentication-and-management Specification

## Purpose
Provides end-to-end user identity authentication, Argon2id/Bcrypt credential hashing, JWT issuance and lifecycle enforcement, role-based access control (RBAC), administrative user management, and disaster-recovery password resets for HarukazeCockpit.

## Requirements

### Requirement: User Authentication and JWT Issuance
The system SHALL provide an authentication endpoint at `POST /api/v1/auth/login` to authenticate users using their username and password. Upon successful validation against the stored salted hash, the system SHALL issue an RFC 7519 compliant JSON Web Token (JWT) containing the user identity, username, and assigned role (`admin` or `operator`).
1. The token expiration SHALL default to 120 minutes (2 hours).
2. The token expiration SHALL be configurable via the environment variable `ACCESS_TOKEN_EXPIRE_MINUTES`. If the variable is unset, commented out, or empty, the system SHALL fall back to the 120-minute default.
3. The system SHALL reject invalid credentials with HTTP 401 Unauthorized without distinguishing between non-existent username and wrong password.

#### Scenario: Successful login with default token lifespan
- **WHEN** user submits valid username and password to `/api/v1/auth/login`
- **THEN** system responds with HTTP 200 OK containing access_token, token_type "bearer", and user metadata with token valid for 2 hours

#### Scenario: Login failed due to wrong password
- **WHEN** user submits invalid password to `/api/v1/auth/login`
- **THEN** system responds with HTTP 401 Unauthorized and does not disclose user existence

### Requirement: Administrative User Lifecycle Management
The system SHALL provide REST endpoints under `/api/v1/users` accessible strictly by users with the `admin` role for listing, creating, deleting, and updating users and their passwords.
1. Self-service public user registration SHALL NOT be provided.
2. An admin user SHALL NOT be able to delete their own current account.
3. The system SHALL enforce that at least one active admin account exists at all times.
4. Non-admin users attempting to access `/api/v1/users` endpoints SHALL receive an HTTP 403 Forbidden response.

#### Scenario: Admin creates new operator account
- **WHEN** an authenticated admin requests `POST /api/v1/users` with username "operator1" and valid password
- **THEN** system hashes password with salt, persists user with role "operator", and returns HTTP 201 Created without password hash

#### Scenario: Non-admin denied user management access
- **WHEN** an authenticated user with role "operator" requests `GET /api/v1/users`
- **THEN** system responds with HTTP 403 Forbidden

#### Scenario: Admin prevented from deleting self
- **WHEN** an authenticated admin requests `DELETE /api/v1/users/{self_id}`
- **THEN** system rejects with HTTP 400 Bad Request indicating self-deletion is disallowed

### Requirement: Configurable Password Complexity Enforcement
The system SHALL validate passwords during account creation and password updates against a configurable regular expression.
1. The default complexity requirement SHALL mandate at least 6 characters, containing at least one uppercase letter (`A-Z`), one lowercase letter (`a-z`), one numeric digit (`0-9`), and one special symbol.
2. The complexity requirement SHALL be configurable via `PASSWORD_COMPLEXITY_REGEX`.
3. If `PASSWORD_COMPLEXITY_REGEX` is commented out, unset, or empty, the system SHALL NOT impose any character set or length constraints on passwords beyond being non-empty strings.

#### Scenario: Password satisfies default complexity
- **WHEN** admin creates an account with password "Hzru@2026!"
- **THEN** password validation succeeds and user is created

#### Scenario: Password rejected by default complexity
- **WHEN** admin creates an account with password "123456"
- **THEN** system rejects with HTTP 422 Unprocessable Entity explaining the complexity rule requirement

#### Scenario: Unrestricted passwords when regex is disabled
- **WHEN** `PASSWORD_COMPLEXITY_REGEX` is commented out or empty, and a password "123" is submitted
- **THEN** system accepts password and generates valid salted hash

### Requirement: Initial Admin Bootstrap and Offline Password Reset CLI
The system SHALL support initial bootstrapping via environment configuration and provide an offline CLI command for administrative disaster recovery.
1. On application startup, if no user with the `admin` role exists in the database, the system SHALL automatically create a root admin user using `INITIAL_ADMIN_USERNAME` (defaulting to "admin") and `INITIAL_ADMIN_PASSWORD` (hashed before persistence). If an admin already exists, this startup routine SHALL NOT overwrite existing passwords.
2. The system SHALL provide an executable CLI script `app.cli.reset_admin` that allows operators with direct host access to reset the admin password directly in the database without requiring an active Web session or knowledge of the old password.

#### Scenario: Automated bootstrap on empty database
- **WHEN** application boots with an empty `users` table and `INITIAL_ADMIN_PASSWORD` configured
- **THEN** system creates admin account with hashed password and logs successful bootstrap

#### Scenario: Offline password reset via CLI
- **WHEN** operator executes `python -m app.cli.reset_admin --username admin --password "NewSecure@2026"` in host environment
- **THEN** script updates database with new password hash and confirms password reset completion

### Requirement: Dynamic Self-Service Password Change Permission Toggle
The system SHALL support dynamic administration of whether non-admin users are permitted to change their own passwords.
1. The system SHALL maintain a dynamic configuration setting `allow_user_password_change` in the database.
2. Administrators SHALL be able to query and update this setting via `GET /api/v1/settings/security` and `PUT /api/v1/settings/security`.
3. When `allow_user_password_change` is true, an authenticated user SHALL be permitted to update their password via `PUT /api/v1/auth/me/password` upon verifying their current password.
4. When `allow_user_password_change` is false, requests by non-admin users to `PUT /api/v1/auth/me/password` SHALL be rejected with HTTP 403 Forbidden.

#### Scenario: Operator changes password when allowed
- **WHEN** `allow_user_password_change` is true and operator submits correct current password and valid new password to `PUT /api/v1/auth/me/password`
- **THEN** system updates password hash and responds with HTTP 200 OK

#### Scenario: Operator blocked from changing password when disabled
- **WHEN** `allow_user_password_change` is false and operator requests `PUT /api/v1/auth/me/password`
- **THEN** system responds with HTTP 403 Forbidden explaining self-service password modification is disabled by administrator
