# Proposal

## Why

HarukazeCockpit 目前主要作为内部或开发环境的运维平台运行，所有 API 与前端界面均处于免鉴权开放状态，缺乏多账号隔离、操作审计归属与身份准入机制。
为了支持多成员协作、保护基础设施免受非授权访问，并保障关键管理操作（如账号创建与密码重置）的控制权，系统需要引入安全合规的账号管理与身份鉴权机制。

## What Changes

- **多用户与角色体系**：支持 `admin`（管理员）与 `operator`（操作员）多账号使用；所有正常登录的账号均可使用系统的完整运维功能；管理员拥有账号增删改查权限。
- **禁用自主注册**：系统不提供对外注册接口与入口，所有账号由系统管理员创建与分发。
- **加盐密码哈希存储**：密码采用行业标准安全哈希（Argon2id/Bcrypt）存储，杜绝明文持久化与传输泄露。
- **密码复杂度与可配置化**：默认要求至少 6 位且包含大小写字母、数字及特殊符号；支持在配置文件中通过正则表达式修改规则，注释或留空则解除密码强度及长度限制。
- **JWT 鉴权与生命周期可配置化**：Token 默认有效期为 2 小时；可通过配置文件灵活调整过期时长，注释或留空则自动回退至默认 2 小时。
- **全开放接口鉴权与 WebSocket 拦截**：向外开放的 API（除登录和健康探针外）以及 PTY 终端 WebSocket 必须验证有效的 JWT Token。
- **管理员自举引导与本地容灾重置**：初次启动时可通过环境变量自动生成管理员账号；提供服务器本地 CLI 脚本用于在忘记密码时离线重置管理员密码。
- **普通用户改密权限动态开关**：管理员可在 Web 端动态控制是否允许普通用户修改自身密码。
- **独立无泄露登录界面**：前端增加专属登录页，主题固定使用深红色系工业风，不随系统亮暗或自定义主题切换以防信息外泄；居中显示 `HarukazeCockpit.svg` Logo 与输入框；前端路由守卫强制拦截未鉴权访问。
- **系统设置中心集成账号管理**：在设置中心新增“账号管理”专属标签页，供管理员进行账号全生命周期管理及全局改密开关配置。

## Capabilities

### New Capabilities
- `user-authentication-and-management`: 涵盖用户模型、密码哈希、JWT 鉴权拦截器、账号管理 API、CLI 密码重置脚本、前端红色主题登录页面以及系统设置中心的账号管理功能。

### Modified Capabilities
- `web-cockpit-frontend`: 增加前端全局路由守卫拦截机制，未登录强制重定向至登录页；Axios 拦截 401 自动登出；设置中心集成账号管理。
- `api-and-credential-service`: 现有向外暴露的业务 REST API 及终端 WebSocket 增加强制 JWT 依赖鉴权校验与角色验证。

## Impact

- **数据模型**：新增 `users` 表和轻量系统配置项，需要增加 Alembic 迁移脚本。
- **后端架构**：FastAPI 全局与路由依赖项新增 `get_current_active_user` 与 `require_admin`；PTY WebSocket 握手增加 Token 校验。
- **配置项**：新增 `INITIAL_ADMIN_USERNAME`、`INITIAL_ADMIN_PASSWORD`、`ACCESS_TOKEN_EXPIRE_MINUTES`、`PASSWORD_COMPLEXITY_REGEX` 等环境变量。
- **前端架构**：增加 `LoginView.vue`、`authStore`、Vue Router 全局前置守卫、Axios 401 拦截器，以及在 `SettingsView.vue` 中集成账号管理面板。
