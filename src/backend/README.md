# hzrukazeCockpit Backend

hzrukazeCockpit 智能运维驾驶舱与多 Agent 协同编排平台自研后端服务。

基于 **Python 3.12** 与 **FastAPI** 异步微服务架构，全面采用高性能 Python 包管理器 **[uv](https://github.com/astral-sh/uv)** 进行包依赖与虚拟环境管理。

---

## 目录分层架构

```text
src/backend/
├── app/
│   ├── core/         # 全局配置 (Pydantic Settings)、常量与日志配置
│   ├── api/          # 路由聚合与版本化控制器 (v1/health 等)
│   ├── db/           # 异步数据库驱动与持久化 (SQLAlchemy 2.0 / asyncpg)
│   ├── models/       # 数据模型与领域实体定义
│   ├── services/     # 领域业务服务逻辑与业务编排
│   ├── workers/      # Temporal 长任务工作流与活动执行器
│   ├── adapters/     # 设备连接协议适配器 (Linux OpenSSH、交换机网络驱动等)
│   └── main.py       # FastAPI 应用工厂入口与生命周期管理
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

### 启动开发服务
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
- **交互式 API 文档 (Swagger UI)**: `http://localhost:8000/docs`
- **ReDoc 接口文档**: `http://localhost:8000/redoc`

---

## 自动化测试与代码质量

### 运行自动化测试
```bash
# 在 src/backend 目录下
uv run pytest

# 或在项目根目录下
uv run --project src/backend pytest
```

### 代码检查与格式化
```bash
# 代码静态分析与规范检查
uv run --project src/backend ruff check src/backend tests

# 自动修复可优化代码
uv run --project src/backend ruff check --fix src/backend tests

# 代码自动格式化
uv run --project src/backend ruff format src/backend tests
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
