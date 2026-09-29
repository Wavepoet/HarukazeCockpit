# Tasks

## 1. uv 项目配置与环境初始化 (uv Project Setup & Environment)

- [x] 1.1 编写 `src/backend/pyproject.toml`（声明 PEP 621 元数据、FastAPI/SQLAlchemy/Temporal 核心依赖及 Hatchling 构建配置）与 `.python-version`（3.12），验证工程配置语法合法
- [x] 1.2 编写 `src/backend/.gitignore` 排除虚拟环境 `.venv/` 与缓存，并在 `src/backend/` 运行 `uv sync` 生成锁文件 `uv.lock`，验证虚拟环境构建成功

## 2. 后端分层架构与 FastAPI 应用骨架实现 (Application Layering & FastAPI Factory)

- [x] 2.1 创建 `src/backend/app/` 及其各层级目录（`core/`, `api/`, `db/`, `models/`, `services/`, `workers/`, `adapters/`）并配置 `__init__.py`，验证模块导入路径就绪
- [x] 2.2 编写 `src/backend/app/core/config.py` 全局配置类（基于 `pydantic-settings`），验证支持从环境变量与默认值加载配置
- [x] 2.3 编写 `src/backend/app/api/v1/health.py` 探针接口与 `src/backend/app/main.py` FastAPI 应用工厂，验证应用入口可正确响应 `/api/v1/health`

## 3. 自动化测试与工程文档 (Testing & Documentation)

- [x] 3.1 在 `tests/` 目录下编写 `test_health.py` 自动化测试用例，运行 `uv run pytest`，验证测试用例全量通过
- [x] 3.2 编写 `src/backend/README.md`，详细记录使用 `uv` 进行依赖同步、本地启动与测试运行的操作指引，验证文档准确完整
