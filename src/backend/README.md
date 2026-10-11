# hzrukazeCockpit Backend

hzrukazeCockpit 智能运维驾驶舱与多 Agent 协同编排平台自研后端服务。

基于 **Python 3.12** 与 **FastAPI** 异步微服务架构，全面采用高性能 Python 包管理器 **[uv](https://github.com/astral-sh/uv)** 进行包依赖与虚拟环境管理。

---

## 目录分层架构

```text
src/backend/
├── alembic/          # 数据库结构版本演进与迁移脚本
├── app/
│   ├── adapters/     # 设备连接协议适配器 (Linux OpenSSH、网络交换机驱动、命令网关)
│   ├── api/          # 路由聚合与版本化控制器 (v1/health、devices、collectors、rules、audit 等)
│   ├── core/         # 全局配置 (Pydantic Settings)、常量与日志配置
│   ├── db/           # 异步数据库驱动与持久化 (SQLAlchemy 2.0 / asyncpg)
│   ├── models/       # 数据模型与领域实体定义 (assets、rules、audit_logs)
│   ├── rules/        # 轻量规则引擎中枢 (正则索引池、YAML仓储、双模同步、离线Dry-Run)
│   ├── schemas/      # Pydantic 数据契约与序列化模型 (collector、device、rule、run 等)
│   ├── services/     # 领域业务服务 (Agent计算沙箱、状态快照采集器、CollectorTemplateManager热加载、凭据集成)
│   ├── temporal/     # Temporal 长任务编排 (Workflows、Activities、Client、Worker)
│   └── main.py       # FastAPI 应用工厂入口与生命周期管理 (含内嵌 Worker 协程管理)
├── pyproject.toml    # PEP 621 项目元数据与依赖配置
├── .python-version   # 运行时 Python 版本锁定 (3.12)
├── uv.lock           # uv 确定的可复现依赖锁定清单
└── README.md         # 后端工程指引文档
```

---

## 环境准备与依赖安装

### 1. 安装 `uv`
推荐通过官方独立脚本安装：
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. 同步与安装依赖
在 `src/backend/` 目录下执行：
```bash
cd src/backend
uv sync --all-extras
```
`uv` 将自动获取/复用 Python 3.12 运行时，创建独立虚拟环境 `.venv/`，并依据 `uv.lock` 高速安装全部生产与开发依赖。

---

## 本地启动与服务运行

### 1. 启动 FastAPI Web 服务
```bash
# 在 src/backend 目录下
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
或从项目根目录启动：
```bash
uv run --project src/backend uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

服务启动后可访问：
- **健康检查探针**: `http://localhost:8000/api/v1/health`
- **采集器模板接口**: `http://localhost:8000/api/v1/collectors`
- **交互式 API 文档 (Swagger UI)**: `http://localhost:8000/docs`
- **ReDoc 接口文档**: `http://localhost:8000/redoc`

### 2. 启动 Temporal 长任务 Worker
平台支持生产隔离与本地敏捷调试两种 Worker 运行模式：

- **模式 A (生产推荐：独立多进程 Worker)**：
  独立于 Web 进程，具备容器化隔离调度与水平扩展能力：
  ```bash
  uv run python -m app.temporal.worker
  ```
- **模式 B (开发推荐：单终端 Lifespan 内嵌 Worker)**：
  通过设置环境变量由 FastAPI `lifespan` 在后台自动启动并发协程，单终端即可完成全栈调试：
  ```bash
  EMBEDDED_WORKER=true uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
  ```

---

## 自动化测试与代码质量

### 运行自动化测试
工程测试套件位于根目录 `tests/`，覆盖 114 项高强度测试用例（包括适配器、ORM 模型、规则引擎、计算沙箱、状态快照采集、采集器模板热加载、分布式工作流与 Vault 凭据）：
```bash
# 在 src/backend 目录下
uv run pytest ../../tests/

# 或在项目根目录下
uv run --project src/backend pytest tests/
```

### 代码检查与格式化
```bash
# 代码静态分析与规范检查
uv run ruff check . && uv run ruff check ../../tests/

# 自动修复可优化代码
uv run ruff check --fix . && uv run ruff check --fix ../../tests/

# 代码自动格式化
uv run ruff format . ../../tests/
```

---

## 依赖管理指南

使用 `uv` 管理第三方依赖（请勿使用原生的 `pip` 直接安装）：

- **新增生产依赖**:
  ```bash
  uv add package-name
  ```
- **新增开发/测试依赖**:
  ```bash
  uv add --dev package-name
  ```
- **移除依赖**:
  ```bash
  uv remove package-name
  ```
- **更新锁定清单**:
  ```bash
  uv lock --upgrade
  ```
