# Design

## Context

hzrukazeCockpit 本地基础设施已就绪。自研后端需承担 REST API 路由、Temporal 长任务调度、设备免客户端连接与安全审计规则等重任。为奠定可靠的软件工程底座，采用现代高性能包管理器 `uv` 进行依赖和虚拟环境管理。详见 `proposal.md`。

## Goals / Non-Goals

**Goals:**
- 在 `src/backend/` 初始化标准的 `uv` 工程，生成 PEP 621 `pyproject.toml` 并锁定 Python 3.12。
- 确立清晰的分层模块骨架（`core/`, `api/`, `db/`, `models/`, `services/`, `workers/`, `adapters/`），规范职责边界。
- 提供可运行的 FastAPI 应用工厂 `app.main:create_app` 与基础探针接口 `GET /api/v1/health`。
- 配置基于 `pydantic-settings` 的全局配置对象，支持从环境变量或 `.env` 动态载入配置。
- 在顶层 `tests/` 建立首个自动化测试用例，验证 `uv run pytest` 全绿通过。

**Non-Goals:**
- 不在此变更中引入业务具体的数据库实体表迁移或复杂的 Temporal 工作流代码。
- 不在此变更中实现真实受管设备的远程连接逻辑。

## Decisions

### 1. 采用 `uv` + Python 3.12 独立运行时环境
- **决定**：使用 `uv` 统一管理 Python 版本与虚拟环境，通过 `.python-version` 显式锁定 `3.12`，生成 `uv.lock`。
- **理由**：宿主机环境自带的 Python 3.14/3.15 过于前沿，部分 C 扩展库和三方 SDK（如特定异步网络驱动）尚未完全适配；`uv` 内部提供独立沙箱化的 CPython 3.12，生态最稳定且依赖解析速度提升十倍以上。

### 2. PEP 621 标准与 Hatchling 构建系统
- **决定**：采用现代 Python 标准 `pyproject.toml`，构建后端选用 `hatchling`，以可编辑安装（editable mode）支持将 `app` 包导出，方便测试用例无论在根目录还是子目录均可直接 `import app`。
- **理由**：告别遗留的 `setup.py` 与专属 lock 格式，全面对齐 Python 官方标准 PEP 517/518/621。

### 3. 分层模块化目录设计
- **决定**：
  - `app/core/`：全局配置 `config.py`（Pydantic Settings），日志与常量。
  - `app/api/`：API 路由（`api/v1/router.py`, `api/v1/endpoints/`）。
  - `app/db/`：异步会话与引擎抽象（SQLAlchemy 2.0 异步引擎预留接口）。
  - `app/models/`：数据实体定义。
  - `app/services/`：领域业务服务。
  - `app/workers/`：Temporal 工作流与活动定义。
  - `app/adapters/`：Linux OpenSSH 与网络设备抽象接口。
- **理由**：职责单一且高内聚，为后续由各专业 Agent 填充各领域实现打好骨架。

### 4. 自动化测试接入
- **决定**：在顶层 `tests/` 目录编写 `test_health.py`，使用 `httpx.AsyncClient` 与 `ASGITransport` 测试 FastAPI 探针。
- **理由**：不依赖端口监听直接在进程内对 ASGI 协议进行极速验证，测试运行时间在毫秒级。

## Risks / Trade-offs

- **[风险] 跨层级导入 `app` 找不到模块** → **缓解方案**：在 `pyproject.toml` 中配置 `[tool.hatch.build.targets.wheel]` 包含 `app`，并在 `tests/` 或根目录使用 `uv run --project src/backend pytest`。
