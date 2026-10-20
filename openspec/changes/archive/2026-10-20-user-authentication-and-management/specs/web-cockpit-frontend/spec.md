# Spec Delta

## ADDED Requirements

### Requirement: Fixed Red-Theme Centered Login View
The Web Cockpit SHALL provide a dedicated login view at route `/login` rendered in a fixed deep-red theme independent of any system-wide or user-configured theme preferences.
1. The login view SHALL NOT apply or reflect the active `[data-theme]` setting (including dark, light, or custom accents) to prevent exposing internal theme preferences prior to authentication.
2. The login interface SHALL render all essential inputs strictly centered vertically and horizontally on the viewport.
3. The `HarukazeCockpit.svg` logo and system name SHALL be positioned directly above the username and password input controls.
4. The password input field SHALL provide an interactive toggle to switch between hidden mask and cleartext display.
5. The login view SHALL NOT display any registration links, registration buttons, or self-service account creation flows.

#### Scenario: User navigates to login page
- **WHEN** user visits `/login`
- **THEN** page renders with fixed red theme, displays centered SVG logo and credentials inputs, and contains no registration controls

#### Scenario: Submitting invalid credentials on login view
- **WHEN** user enters invalid credentials and clicks login button
- **THEN** UI displays an error notice indicating invalid username or password without leaving the login view

### Requirement: Global Route Guard and Token Lifecycle Management
The Web Cockpit frontend SHALL enforce route protection using a global router navigation guard.
1. Any navigation targeting a route other than `/login` when no valid authentication token is present in the application state SHALL be redirected to `/login` preserving the intended destination in a query parameter (e.g. `?redirect=...`).
2. When any HTTP request receives an HTTP 401 Unauthorized response, the frontend HTTP client SHALL automatically clear stored session tokens and redirect the user to `/login`.
3. Upon successful login, the frontend SHALL redirect the user to their originally requested path or default to the root dashboard `/`.

#### Scenario: Unauthenticated access redirected
- **WHEN** an unauthenticated visitor navigates directly to `/devices`
- **THEN** router redirects visitor to `/login?redirect=%2Fdevices`

#### Scenario: Automatic logout on token expiry
- **WHEN** user performs an action after token expiration resulting in an HTTP 401 response
- **THEN** frontend clears state and redirects user to `/login`

### Requirement: System Settings Account Management Panel
The Web Cockpit SHALL provide a dedicated "账号管理" (Account Management) tab within `SettingsView`.
1. The account management tab SHALL be visible and accessible only when the logged-in user possesses the `admin` role.
2. The panel SHALL display the list of all registered users with their username, role, active status, creation date, and management actions (reset password, toggle status, delete).
3. The panel SHALL provide an administrative toggle to enable or disable "允许普通用户修改密码" (Allow users to change password).
4. For non-admin users, if self-service password modification is enabled by the administrator, a self-service password change card SHALL be displayed in the user profile/settings view; if disabled, all self-service password change controls SHALL remain hidden.

#### Scenario: Admin views account management in settings
- **WHEN** an authenticated admin opens `SettingsView`
- **THEN** "账号管理" tab is available displaying user management table and the user password change policy toggle

#### Scenario: Operator view with password change disabled
- **WHEN** an authenticated operator opens `SettingsView` while `allow_user_password_change` is false
- **THEN** "账号管理" tab is hidden and self-service password change controls are not displayed
