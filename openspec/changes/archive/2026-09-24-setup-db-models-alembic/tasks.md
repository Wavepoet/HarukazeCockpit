# Tasks

## 1. 依赖扩充与异步数据库基石 (Dependencies & Async Engine)

- [x] 1.1 在 `src/backend/` 中通过 `uv add alembic` 引入数据库迁移工具，更新 `pyproject.toml` 与 `uv.lock`，验证 `uv run python -c "import alembic"` 成功
- [x] 1.2 编写 `src/backend/app/db/base.py`，定义遵循 SQLAlchemy 2.0 的 `Base(DeclarativeBase)` 与 `TimestampMixin`（含自增 ID、UTC 时间戳），验证基类可正常继承
- [x] 1.3 编写 `src/backend/app/db/session.py`，配置 `create_async_engine`、`async_sessionmaker` 与 `get_db_session` 生成器，并在 `src/backend/app/main.py` 的 lifespan 中接入数据库引擎生命周期，验证无错误启动

## 2. 核心领域实体模型实现 (Core Domain Models)

- [x] 2.1 编写 `src/backend/app/models/device.py` 声明 `DeviceAsset` 实体（含名称、IP、端口、类别、平台、OpenBao 凭据引用及状态），验证唯一性索引与模型字段合法
- [x] 2.2 编写 `src/backend/app/models/security_rule.py` 声明 `SecurityRule` 实体（含规则编码、作用层级、名称、类别、JSON 平台与环境范围、匹配算法、动作及风险等级），验证 JSON 结构化存储映射
- [x] 2.3 编写 `src/backend/app/models/audit_log.py` 声明 `CommandAuditLog` 实体（含工作流追踪 ID、设备外键、操作者、命令文本、判决动作、退出码、耗时及日志路径），并在 `src/backend/app/models/__init__.py` 统一暴露导出，验证所有模型导入正常

## 3. Alembic 异步迁移支持与自动化测试 (Migrations & Automated Tests)

- [x] 3.1 初始化 `src/backend/alembic/` 与 `src/backend/alembic.ini`，配置 `env.py` 支持异步引擎与 `Base.metadata` 自动发现，并生成首个版本迁移脚本，验证迁移配置无语法错误
- [x] 3.2 在 `tests/` 目录下编写 `test_db_models.py` 自动化测试用例，覆盖实体模型属性初始化、约束声明与会话依赖，运行 `uv run pytest`，验证测试全量通过
