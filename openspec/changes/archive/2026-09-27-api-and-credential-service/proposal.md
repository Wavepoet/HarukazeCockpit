# Proposal: API 服务层、零信任凭据金库与实时审计流 (api-and-credential-service)

## Why

hzrukazeCockpit 已具备底层的免客户端设备适配器网关 (`DeviceAdapterGateway`) 与毫秒级安全规则引擎 (`RuleEngine`)，但缺乏面向外部 Web 驾驶舱和多 Agent 智能体的业务服务层、REST/SSE 控制器与统一资产凭据管理。
当前，资产的登录凭据（SSH 密码、私钥、Enable 提权口令）直接面临 AI 提示词注入（Prompt Injection）、数据库拖库渗透以及日志/API 回显泄露的严重安全隐患。现在必须构建统一的 API 服务层，并接入 OpenBao 实现零知识/瞬态只写的凭据金库与全链路脱敏，同时通过 Server-Sent Events (SSE) 为 Web HUD 提供低延迟、轻量级的实时命令审计流。

## What Changes

- **OpenBao 异步凭据金库客户端 (`OpenBaoClient`)**：基于 `httpx.AsyncClient` 接入 OpenBao KV-v2，实现设备凭据的托管存储、瞬态内存提取与注销清理，实现数据库零密文。
- **全链路敏感信息脱敏器 (`Sanitizer`)**：提供正则脱敏引擎，在审计日志落盘、会话流持久化与实时广播前，自动屏蔽命令与输出中的敏感口令、私钥块及 Token。
- **设备资产与统一执行代理服务 (`DeviceService`)**：提供设备全生命周期管理、连通性探测、以及在 SSH 握手瞬间按需读取金库凭据并交由网关执行的完整业务闭环。
- **审计事件广播中心 (`AuditLogBroadcaster`)**：基于 `asyncio.Queue` 内存发布-订阅模型，支撑多端实时下发执行判定、拦截与工单审批事件。
- **RESTful 与 SSE API 控制器 (`/api/v1/devices`, `/api/v1/audit-logs`)**：对外暴露符合零信任原则的接口（Write-Only 凭据、脱敏模型响应、`text/event-stream` 实时流）。

## Capabilities

### New Capabilities
- `api-and-credential-service`: 覆盖设备资产 CRUD、OpenBao 零知识凭据流转、指令代理执行与前置安全拦截、全链路口令脱敏、以及基于 SSE 的实时审计事件广播规范。

### Modified Capabilities
<!-- 无现有主能力规范变更，属于全新能力扩展 -->

## Impact

- **Affected Code**:
  - `src/backend/app/core/config.py`: 增加 OpenBao 配置项。
  - `src/backend/app/core/sanitizer.py`: 全新敏感脱敏工具。
  - `src/backend/app/services/vault.py`: 全新 OpenBao 客户端。
  - `src/backend/app/services/device_service.py`: 全新设备资产业务层。
  - `src/backend/app/services/audit_service.py`: 全新审计与广播服务。
  - `src/backend/app/schemas/`: 全新 Pydantic 输入输出契约。
  - `src/backend/app/api/v1/`: 全新路由控制器与路由聚合。
- **Dependencies**: 充分利用现有 `httpx`, `fastapi`, `sqlalchemy` 等依赖，无需引入第三方重依赖（如 `hvac`）。
- **Security & APIs**: 对外绝不暴露真实密码或私钥，所有输出模型严格剔除凭据字段。
