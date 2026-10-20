# Design

## Context

HarukazeCockpit 本地 PostgreSQL 容器（含 `hzrukaze_core` 业务库，监听端口 5432）已通过 Docker Compose 部署就绪；后端工程已确立 `src/backend/app/db/` 与 `app/models/` 目录边界，并在 `app.core.config.settings` 中提供了计算属性 `SQLALCHEMY_DATABASE_URI`。详见 `proposal.md`。

## Goals / Non-Goals

**Goals:**
- 基于 SQLAlchemy 2.0 异步驱动（`asyncpg`）构建高内聚的会话管理器与依赖注入生成器 `get_db_session`。
- 定义遵循现代化 `Mapped` 强类型语法的统一基类 `Base` 与 `TimestampMixin`。
- 实现三大核心业务实体：
  - `DeviceAsset`：受管设备元数据与凭据引用（无明文存储）；
  - `SecurityRule`：命令监控与代码审计规则实体，支持 JSON 数组列；
  - `CommandAuditLog`：命令执行流水与安全审计记录，关联 PTY 日志存储路径。
- 初始化支持异步运行的 Alembic 迁移工具链，完成首期表结构自动生成。
- 在 `tests/` 中建立模型字段、约束与会话事务的自动化测试。

**Non-Goals:**
- 不在此变更中实现真实的 SSH 连接建立或设备交互（由后续 Part 2 适配层承接）。
- 不在此变更中实现正则匹配引擎或规则热加载（由后续 Part 3 规则引擎承接）。
- 不在此变更中编写 Temporal Workflow/Activity 业务逻辑。

## Decisions

### 1. SQLAlchemy 2.0 异步引擎与依赖注入
- **决定**：使用 `create_async_engine(settings.SQLALCHEMY_DATABASE_URI, pool_pre_ping=True, pool_size=10, max_overflow=20)`，配合 `async_sessionmaker(class_=AsyncSession, expire_on_commit=False)`。
- **理由**：`asyncpg` 是当前 Python 异步 PostgreSQL 驱动中性能与稳定性最高的方案；`expire_on_commit=False` 避免在事务提交后访问实体属性触发隐式 I/O 阻塞。
- **替代方案**：Tortoise-ORM 或 SQLModel。前者生态与复杂查询支持弱于 SQLAlchemy 2.0；后者主要面向轻量级 API 绑定，对于复杂企业级约束与 Alembic 高级迁移的控制力弱于原生 SQLAlchemy 2.0。

### 2. 统一基类与通用时间戳设计
- **决定**：继承 `DeclarativeBase`，并通过 `TimestampMixin` 提供 `id: Mapped[int]`、`created_at: Mapped[datetime]`（时区 UTC）与 `updated_at: Mapped[datetime]`。
- **理由**：强类型与现代 IDE 补全友好，确保全表时间戳统一使用带时区的 UTC 时间，避免生产跨时区数据错乱。

### 3. 设备凭据绝对隔离（Zero-Plaintext-Credential）
- **决定**：`DeviceAsset` 仅存储 `credential_ref`（如 `secret/devices/node-01`）和 `auth_type`（如 `vault_token`、`private_key`），数据库绝不包含任何密码或私钥密文。
- **理由**：严格对齐安全架构，受管凭据统一由 OpenBao 金库托管，将数据库脱敏与凭据泄露风险归零。

### 4. 规则作用域的 JSON 结构化存储
- **决定**：`SecurityRule` 的 `target_platforms`（如 `["linux-all", "cisco-ios"]`）与 `env_scope`（如 `["prod"]`）采用 SQLAlchemy 的 `JSON` 类型。
- **理由**：与底层 PostgreSQL 的原生 JSONB 高度契约兼容，同时在 Python 代码层直接映射为 `list[str]`，无需手动拆分拼接逗号字符串。

### 5. Alembic 异步迁移支持
- **决定**：在 `alembic/env.py` 中使用 `async_engine_from_config` 与 `connection.run_sync(do_run_migrations)` 异步运行迁移。
- **理由**：统一使用 `asyncpg` 驱动执行迁移，避免为迁移而额外引入同步 `psycopg2` 驱动依赖。

## Risks / Trade-offs

- **[风险] 自动化测试强依赖宿主机 PostgreSQL 导致断网或离线测试失败**  
  → **缓解方案**：在 `tests/` 中编写针对模型实例属性、默认值与字典序列化的轻量测试；对于数据库事务测试，可复用本地已起的 PostgreSQL 容器，或在无法连接数据库时优雅降级。
- **[风险] Alembic 自动生成（autogenerate）遗漏模型**  
  → **缓解方案**：在 `app/models/__init__.py` 中显式导入全部数据模型类，并在 `alembic/env.py` 统一引用 `from app.models import Base; target_metadata = Base.metadata`。
