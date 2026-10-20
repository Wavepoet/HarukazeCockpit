# Design

## Context

hzrukazeCockpit 采用 FastAPI（异步后端）+ PostgreSQL（SQLAlchemy 2.0 Async + Alembic）+ Vue 3（Pinia + Vue Router + TailwindCSS）的前后端分离架构。当前所有业务 API 和 PTY WebSocket 均为公开访问，未进行会话鉴权。详细背景见 `proposal.md`。

## Goals / Non-Goals

**Goals:**
- 提供基于 JWT（RFC 7519）的会话认证机制，并在 FastAPI 依赖注入层统一强制鉴权（提供白名单豁免）。
- 实现基于 Argon2id/Bcrypt 的加盐哈希存储与校验，并在系统启动时根据环境变量自举管理员，同时提供脱机 CLI 重置工具。
- 实现密码复杂度与 Token 过期时间的动态可配置化（可通过配置文件注释或环境变量关闭/回退）。
- 实现动态配置项 `allow_user_password_change`，管理员在 Web 界面可实时开启或关闭普通用户修改密码功能。
- 前端实现不随系统主题变动的独立红色安全工业风居中登录页，并挂载全局路由守卫与 Axios 401 拦截器。
- 在 `SettingsView` 中为管理员呈现账号生命周期管理与密码策略配置。

**Non-Goals:**
- 不引入外部庞大的 OAuth2/OpenID Connect/Keycloak 独立服务，采用轻量内建存储，保持单机/本地部署的简易性。
- 不支持对外开放的注册流程（必须由管理员创建）。
- 目前不对具体普通功能做更细粒度的 RBAC 权限裁剪（所有正常登录账号共享完整运维功能，仅用户增删改与安全配置由 admin 专属）。

## Decisions

### 1. 密码哈希方案：Passlib / Pwdlib (Bcrypt / Argon2)
- **选择**：采用标准 `passlib[bcrypt]` 或 `pwdlib` 提供的自适应加盐哈希。
- **理由**：安全防碰撞、防彩虹表且具备抵抗 GPU 爆破的自适应计算成本，无需手动维护 salt。
- **备选方案**：自研加盐 SHA256（安全性不足，不推荐）；外部 IAM（如 Keycloak，架构过重）。

### 2. JWT 会话机制与过期控制
- **选择**：使用 `pyjwt` 签发 HS256 JWT，载荷携带 `sub` (user_id), `username`, `role`, `exp`。
- **配置化**：通过 `settings.ACCESS_TOKEN_EXPIRE_MINUTES` 控制过期时间。当配置不存在或为 None 时，默认使用 120 分钟（2 小时）。
- **备选方案**：服务端 Session + Redis 存储（增加了 Redis 强依赖与分布式状态，JWT 更利于无状态多进程伸缩）。

### 3. 密码复杂度校验可插拔设计
- **选择**：在 `settings` 中配置 `PASSWORD_COMPLEXITY_REGEX`。后端接收到注册/改密请求时，若正则非空则执行匹配；若未配置或注释则放行。
- **默认正则**：`^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[!@#$%^&*()_+\-=\[\]{}|;:,.<>?]).{6,}$`。

### 4. 动态系统设置存储 (`system_settings`)
- **选择**：使用轻量级键值表 `system_settings (key String PK, value String, updated_at DateTime)`。
- **理由**：管理员切换“允许普通用户修改密码”后立即持久化至 DB，所有后端工作进程即时可查，重启不丢失，无需修改配置文件。

### 5. API 鉴权拦截与 WebSocket 握手
- **选择**：
  - REST 端点：在 API 路由或全局依赖项中注入 `Depends(get_current_active_user)`，对于 `/auth/login`、`/health`、`/docs` 使用开放声明。对于 `/users` 路由注入 `Depends(require_admin)`。
  - PTY WebSocket：在 `/api/v1/pty/ws` 握手阶段，提取 query 参数 `token`，通过 `decode_access_token` 校验，非法时以 `code=4001` 终止连接。

### 6. 前端登录页面与主题隔离
- **选择**：
  - 新建 `src/frontend/src/views/LoginView.vue`。
  - 登录界面采用专用的局部 Tailwind 类（如 `bg-stone-950` 底色搭配 `#dc2626`/`#991b1b` 红色强调与透明磨砂卡片），**不读取或写入 `document.documentElement` 的 theme class**，确保主题设置不外泄。
  - 垂直水平居中，上方展示 `hzrukazeCockpit.svg`，中心放置登录表单。

## Risks / Trade-offs

- **[Risk] JWT Token 无法主动吊销**
  → **Mitigation**：Token 默认生命周期较短（2小时）；管理员删除或禁用用户后，`get_current_active_user` 会实时查库校验 `user.is_active`，即使用户手持未过期 Token 也会在下一次 API 调用时被即时拒绝。
- **[Risk] 启动时管理员密码明文配置遗留在环境变量**
  → **Mitigation**：系统启动自举只在 `users` 表完全不存在 admin 时执行一次并写入哈希，后续不再读取。文档中明确建议在部署自举完成后清理或替换该环境变量，并推荐使用脱机 CLI 脚本维护密码。
- **[Risk] 现有前端 API 调用在未带 Token 时报错**
  → **Mitigation**：在 `src/frontend/src/api/` 的 Axios 实例中添加全局 Request 拦截器，自动从 Pinia `authStore` 提取 Token 附加到 `Authorization: Bearer <token>` 头部。

## Migration Plan

1. 执行 Alembic 数据库迁移创建 `users` 和 `system_settings` 表。
2. 后端服务启动，自动自举创建初始 `admin` 账号。
3. 前端部署更新，用户首次进入被路由守卫自动引导至 `/login` 登录。
4. 若管理员忘记密码，可在服务器运行 `python -m app.cli.reset_admin` 重置。
