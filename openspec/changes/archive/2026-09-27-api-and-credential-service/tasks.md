# Tasks: api-and-credential-service

## 1. 基础设施配置与脱敏工具

- [x] 1.1 在 `src/backend/app/core/config.py` 中增加 OpenBao 环境变量与连接参数（`OPENBAO_URL`, `OPENBAO_TOKEN`, `OPENBAO_MOUNT_POINT`, `OPENBAO_TIMEOUT`），并验证配置正常加载。
- [x] 1.2 创建 `src/backend/app/core/sanitizer.py`，实现正则表达式敏感信息脱敏过滤器（支持私钥证书块与密码参数遮蔽），并通过单元测试验证遮蔽准确性。

## 2. OpenBao 异步凭据金库集成

- [x] 2.1 创建 `src/backend/app/services/vault.py`，基于 `httpx.AsyncClient` 实现异步 `OpenBaoClient`（覆盖 KV-v2 `write_credentials`, `read_credentials`, `delete_credentials` 与 `check_health`），并编写 Mock 测试验证请求参数与路径拼接。
- [x] 2.2 建立金库异常继承体系（`VaultError`, `VaultConnectionError`, `VaultSecretNotFoundError`），验证金库断开或密文不存在时的异常抛出。

## 3. 业务服务层与实时审计广播

- [x] 3.1 创建 `src/backend/app/services/audit_service.py`，实现结构化审计日志保存与基于 `asyncio.Queue` 的 `AuditLogBroadcaster` 内存发布-订阅广播中心。
- [x] 3.2 创建 `src/backend/app/services/device_service.py`，实现设备资产事务入库（支持明文写入 OpenBao 仅存索引）、连通性探测、以及执行瞬间调取金库凭据驱动 `DeviceAdapterGateway.execute()`。
- [x] 3.3 编写业务服务单元测试，验证凭据只写流向、Postgres 零密文断言、以及执行后自动投递至审计广播队列。

## 4. API Schemas 与 REST/SSE 控制器

- [x] 4.1 在 `src/backend/app/schemas/device.py` 与 `app/schemas/audit.py` 中定义请求与响应模型，严格标记凭据字段为 `write_only`，并在响应模型中剔除密码和密钥。
- [x] 4.2 创建 `src/backend/app/api/v1/devices.py`，实现设备 CRUD、连通性探测 (`POST /{id}/test-connection`) 与执行代理 (`POST /{id}/execute`) 控制器。
- [x] 4.3 创建 `src/backend/app/api/v1/audit_logs.py`，实现历史审计查询与 `GET /api/v1/audit-logs/stream` SSE 实时流端点。
- [x] 4.4 更新 `src/backend/app/api/v1/router.py`，注册挂载 `devices` 与 `audit_logs` 路由，并验证 FastAPI 文档与路由表。

## 5. 集成测试与验证闭环

- [x] 5.1 编写 `tests/api/test_device_and_audit_api.py`，测试设备注册、列表过滤、命令拦截放行及 SSE 流式响应头。
- [x] 5.2 运行全量单元测试与 API 测试套件 (`cd src/backend && uv run pytest ../../tests/ -v`)，确保全量测试绿色通过。
