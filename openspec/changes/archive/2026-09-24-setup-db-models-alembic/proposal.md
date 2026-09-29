# Proposal

## Why

hzrukazeCockpit 本地 PostgreSQL 容器（含 `hzrukaze_core` 独立库）与 FastAPI 后端工程脚手架已就绪。为了让后续的免客户端设备适配层、安全规则引擎、Temporal 长任务以及业务 API 能够存取受管主机、拦截规则与审计流水，系统亟需建立规范的异步数据持久化层、强类型核心实体模型及版本化数据库迁移机制。

## What Changes

- **依赖扩充**：在 `src/backend/` 中通过 `uv` 引入 `alembic>=1.13.0`，实现可复现的异步数据库版本迁移工具链。
- **异步会话层与连接池抽象**：在 `app/db/session.py` 实现基于 SQLAlchemy 2.0 `create_async_engine` 的异步连接池与 `get_db_session` 会话生成器，并在 `app/main.py` 的应用生命周期（lifespan）中接入数据库探针与资源优雅释放。
- **统一基类与时间戳混入**：在 `app/db/base.py` 建立基于 `DeclarativeBase` 的强类型实体基类与 `TimestampMixin`（提供自增 ID、带时区的 UTC 创建与更新时间戳）。
- **三大核心实体模型定义**：
  - `DeviceAsset`（`app/models/device.py`）：受管主机与网络设备模型，涵盖连接元数据、平台类型与 OpenBao 凭据路径引用。
  - `SecurityRule`（`app/models/security_rule.py`）：对齐命令监控与代码审计规则规范，支持元数据过滤、正则/精确匹配、动作裁决与双模存储映射。
  - `CommandAuditLog`（`app/models/audit_log.py`）：命令执行与安全审计日志模型，记录操作者、关联运行 ID、执行耗时、规则命中及终端 PTY 日志存储路径。
- **Alembic 异步迁移支持**：初始化 `alembic/` 环境并配置 `alembic.ini`，打通 `env.py` 与 `app.core.config.settings`，生成首期核心表结构的迁移版本。
- **自动化测试集成**：在 `tests/` 下建立针对模型字段约束与异步会话事务的测试用例。

## Capabilities

### New Capabilities
- `database-persistence-and-models`: 定义异步数据库会话管理、核心实体模型（设备资产、安全规则、命令审计日志）与 Alembic 数据库迁移机制的行为契约。

### Modified Capabilities
<!-- 无需修改现有主规范的既有需求 -->

## Impact

- **代码模块**：主要涉及 `src/backend/app/db/`、`src/backend/app/models/`、`src/backend/app/main.py` 以及新增的 `src/backend/alembic/`。
- **依赖变更**：在 `src/backend/pyproject.toml` 中新增 `alembic` 依赖，并由 `uv` 锁定于 `uv.lock`。
- **外部环境**：依赖本地已有的 PostgreSQL 容器（`hzrukaze_core` 数据库，默认端口 5432）。
