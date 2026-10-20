# Proposal

## Why

HarukazeCockpit 已经完成了基础容器环境编排与顶层目录规范，但核心业务后端代码空间 `src/backend/` 尚为空白骨架。为了支撑后续自研 API 研发、Temporal 任务调度、设备免客户端连接以及安全规则引擎，需要正式使用现代 Python 工具链 `uv` 建立标准的后端工程脚手架，锁定 Python 3.12 运行时、规范核心依赖体系并提供可运行的 FastAPI 应用入口与自动化健康探针。

## What Changes

- **建立基于 `uv` 的后端项目环境**：
  - 在 `src/backend/` 建立标准 PEP 621 规范的 `pyproject.toml`，配置 Hatchling 构建后端与包依赖。
  - 固定 `.python-version` 为 `3.12`，生成跨平台精确锁文件 `uv.lock`。
  - 配置 `src/backend/.gitignore` 隔绝虚拟环境 `.venv/` 与构建缓存。
- **规划并搭建后端模块分层架构**：
  - 确立 `src/backend/app/` 应用骨架：包含 `core/`（配置中心）、`api/`（路由控制器）、`db/`（数据库连接池）、`models/`（实体模型）、`services/`（领域服务）、`workers/`（Temporal 工作流）与 `adapters/`（设备适配器）。
  - 提供标准的 FastAPI 应用工厂入口 `app/main.py` 与探针路由（`GET /api/v1/health`）。
- **建立自动化测试套件**：
  - 在顶层 `tests/` 目录中建立基础后端测试用例（如健康检查路由与配置加载验证），支持通过 `uv run pytest` 一键全量回归。
- **完善开发指引与文档**：
  - 编写 `src/backend/README.md`，提供使用 `uv` 进行依赖同步、本地热重载调试与测试的标准化命令。

## Capabilities

### New Capabilities
- `backend-service-scaffold`: 规范后端服务基于 `uv` 的工程基石，定义 Python 3.12 运行时约束、FastAPI 应用工厂规范、模块分层标准与自动化健康探针契约。

### Modified Capabilities
<!-- 无现有规格需求变更，本提案为新增后端能力 -->

## Impact

- **后端工程空间**：正式交付 `src/backend/pyproject.toml`、`src/backend/uv.lock`、`src/backend/app/` 核心代码骨架与基础路由。
- **测试空间**：在 `tests/` 下建立首批单元/接口测试用例。
- **开发工具链**：团队后续后端开发统一使用 `uv` 进行极速依赖解析与测试运行。
