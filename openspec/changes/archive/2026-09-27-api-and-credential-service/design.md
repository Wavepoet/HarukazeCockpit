# Design: API 服务层、零信任凭据金库与实时审计流

## Context

HarukazeCockpit 已实现底层的设备适配器网关 (`DeviceAdapterGateway`) 与双模安全规则引擎 (`RuleEngine`)。目前需要构建上层的业务服务层、FastAPI 控制器、OpenBao 凭据金库对接以及实时审计流。详见 `proposal.md`。

## Goals / Non-Goals

**Goals:**
- 构建生产级 FastAPI REST API，支持设备资产 CRUD、连通性探测及命令代理执行。
- 实现零知识（Zero-Knowledge）凭据保护机制，确保任何明文口令、私钥对 AI Agent、PostgreSQL 数据库、日志落盘及 API 响应完全不可见。
- 基于 `httpx.AsyncClient` 封装轻量级异步 `OpenBaoClient`，对接 OpenBao KV-v2 引擎。
- 实现基于 Server-Sent Events (`text/event-stream`) 的低延迟单向审计事件广播机制。
- 构建敏感数据脱敏过滤器，自动遮蔽输出与命令中的密码和私钥。

**Non-Goals:**
- 不在此设计中实现 Web 交互式终端（PTY Shell）的双向 WebSocket（后续作为独立交互模块）。
- 不在此设计中引入分布式 Redis 消息总线（当前单节点/开发部署采用内存 `asyncio.Queue` 广播中心即可满足毫秒级分发）。
- 不在此设计中实现复杂的 RBAC 权限系统（Keycloak 集成在后续认证专项中推进）。

## Decisions

### 决策 1: 采用基于 `httpx.AsyncClient` 的原生异步 OpenBao 客户端，替代 `hvac`
- **选择**: 自行封装轻量级异步 `OpenBaoClient`。
- **原因**: 
  1. `pyproject.toml` 已包含 `httpx>=0.27.0`；
  2. OpenBao 原生兼容 HashiCorp Vault 的标准 HTTP REST API（KV-v2）；
  3. `hvac` 库主要为同步设计，且依赖包庞大；原生异步客户端与 FastAPI / AsyncIO 协程模型天然融合，无线程池切换开销。
- **备选方案**: 引入 `hvac` 或通过子进程调用 `bao CLI`（均过于笨重且阻碍异步并发）。

### 决策 2: 零知识（Zero-Knowledge）与只写（Write-Only）凭据隔离模型
- **选择**:
  - 创建设备时，前端通过 HTTPS 传输凭据，后端在 Controller 层接收后立即调用 `OpenBaoClient` 写入金库；
  - PostgreSQL `device_assets.credential_ref` 仅记录路径索引（如 `devices/switch-01_a8c2`），数据库内不存任何明文或对称加密密钥；
  - 所有 API 响应 Schema（`DeviceResponse`）在 Pydantic 层彻底剥除密码字段；
  - AI Agent 仅传递不透明的 `device_id`，AI 的 Prompt 与 Tool 均无权限访问凭据；
  - 凭据仅在后端内部协程执行 SSH 握手瞬间按需读取，执行完毕即刻随栈销毁。
- **原因**: 根除提示词注入（Prompt Injection）盗取密码、数据库拖库渗透、以及 API/日志回显泄露风险。

### 决策 3: 实时审计流选型：Server-Sent Events (SSE) 优于 WebSocket
- **选择**: 采用 `GET /api/v1/audit-logs/stream` 提供 `text/event-stream` 服务端单向推送。
- **原因**:
  - 驾驶舱 HUD 审计面板属于典型的**单向下行广播**场景；
  - SSE 开箱即用支持浏览器原生断线重连（`EventSource` API）；
  - SSE 基于标准 HTTP 请求，与反向代理、HTTP/2 多路复用和现有认证中间件完美协同；
  - 杜绝双向 WebSocket 带来的反向指令注入攻击面。交互式终端 PTY 后续单独走专属 WebSocket。

### 决策 4: 内存发布-订阅广播中心 (`AuditLogBroadcaster`)
- **选择**: 基于 `asyncio.Queue` 实现多端广播分发器。
- **原因**: 每个连接客户端分配独立缓冲队列，采用弱引用或主动注销生命周期管理，避免阻塞生产者或引发内存泄露。

### 决策 5: 全链路敏感数据脱敏过滤器 (`Sanitizer`)
- **选择**: 在 `app.core.sanitizer` 中实现基于预编译正则表达式的脱敏处理器。
- **覆盖模式**:
  - 私钥证书块：`-----BEGIN (?:[A-Z0-9_-]+ )?PRIVATE KEY-----[\s\S]+?-----END (?:[A-Z0-9_-]+ )?PRIVATE KEY-----`
  - CLI 命令行口令参数：`-p\s*(\S+)`, `--password[=\s]+(\S+)`, `secret\s+(\S+)` 等。

## Risks / Trade-offs

- **[Risk] OpenBao 容器未就绪或未解封 (Unsealed) 导致凭据读写失败**
  - **Mitigation**: `OpenBaoClient` 内置健康检查接口与友好异常包装；在 `test_connection` 与命令执行中给出明确的 `VaultServiceUnavailableError` 提示，避免静默挂起。
- **[Risk] 大量并发 SSE 连接消耗后端内存与文件描述符**
  - **Mitigation**: 客户端连接限制与队列容量上限（`maxsize=100`）；在客户端断开时通过 `try...finally` 立即释放队列并移除订阅集合。
- **[Risk] 数据库外键级联与凭据悬挂**
  - **Mitigation**: 删除设备资产时，提供事务补偿逻辑：先安全软删除/硬删除 OpenBao 对应路径的凭据，再清除 PostgreSQL 中的设备元数据。
