# Proposal

## Why

hzrukazeCockpit 已经完成了基础目录分层与设计规范梳理。为了让项目真正具备本地可运行的基础设施环境，并为后续代码编写提供标准的工程目录与测试空间，需要正式建立单机 Docker Compose 容器编排套件，并规范代码统一收敛于 `src/` 与顶层 `tests/` 目录。

## What Changes

- **建立本地 Docker Compose 运行时底座**：
  - 在 `deploy/docker-compose/` 下编排核心基础设施服务（PostgreSQL 16、Temporal Server、Temporal Web UI、OpenBao 凭据金库、Keycloak 认证中心）。
  - 提供多库自动初始化脚本 `init-db.sh`，在容器首次启动时自动建立 `hzrukaze_core`、`temporal`、`temporal_visibility`、`keycloak` 数据库与独立凭据。
  - 数据持久化卷无缝映射至本地 `./data/storage/...`，保障停机与宿主机重启时数据不丢失。
  - 提供安全配置模版 `.env.example`，避免凭据硬编码。
  - 在项目根目录提供 `compose.yaml` 引用/编排入口，支持标准 `docker compose up -d` 快速启动。
- **演进源码与测试目录架构**：
  - 规范业务代码统一收纳于 `src/`，下设 `src/backend/` 与 `src/frontend/`。
  - 设立顶层自动化测试目录 `tests/`（首期保持扁平，放置基础测试用例与 `.gitkeep`）。
- **同步更新架构规格与主门户导航**：
  - 更新主规格 `project-structure` 中的目录约定，使之与 `src/` 和 `tests/` 保持一致。
  - 维护根目录 `README.md` 的架构拓扑说明。

## Capabilities

### New Capabilities
- `docker-compose-infra`: 规范本地单机 Docker Compose 基础设施编排，包含 PostgreSQL 16 多库初始化、Temporal 工作流引擎、Temporal Web UI、OpenBao 与本地持久化挂载及环境变量管理。

### Modified Capabilities
- `project-structure`: 修改目录骨架要求，正式将源码空间定义为 `src/`（包含 `backend/` 与 `frontend/`）并加入顶层自动化测试目录 `tests/`。

## Impact

- **部署产物**：新增 `deploy/docker-compose/compose.yaml`、`deploy/docker-compose/.env.example`、`deploy/docker-compose/init-db.sh` 及根目录 `compose.yaml`。
- **源码与测试工作区**：代码规范迁移至 `src/backend/`、`src/frontend/`，自动化测试规范确立于 `tests/`。
- **规范同步**：`project-structure` 主规格将演进反映最新的目录形态。
