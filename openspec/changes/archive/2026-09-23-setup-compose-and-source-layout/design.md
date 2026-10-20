# Design

## Context

HarukazeCockpit 架构明确采用单机 Docker Compose 作为首期本地运行与恢复环境。平台运行依赖持久化关系数据库（PostgreSQL）、长任务协调引擎（Temporal）、凭据金库（OpenBao）与身份接入（Keycloak）。同时，源码与测试空间需对齐标准的 `src/` 与 `tests/` 布局。详见 `proposal.md`。

## Goals / Non-Goals

**Goals:**
- 提供生产就绪、开发友好的本地 Docker Compose 编排套件（`deploy/docker-compose/compose.yaml` 与根目录入口）。
- 实现 PostgreSQL 16 单实例多逻辑库自动初始化（`hzrukaze_core`、`temporal`、`temporal_visibility`、`keycloak`）。
- 确保所有中间件数据持久化至 `./data/storage/...`，结合已有的 `data/.gitignore` 隔绝版本库污染。
- 提供完备的 `.env.example`，所有端口、凭据均参数化可配置，避免端口冲突与明文泄露。
- 规范化 `src/backend/`、`src/frontend/` 与 `tests/` 目录组织。

**Non-Goals:**
- 不在此变更中启动并长驻运行容器（仅交付配置与验证编排文件语法合规性）。
- 不在此变更中编写具体的业务后端或前端业务代码（仅建立源码与测试骨架）。

## Decisions

### 1. 单实例 PostgreSQL 多逻辑库自动化初始化
- **决定**：采用单个 PostgreSQL 16 官方镜像，通过挂载 `init-db.sh` 脚本至 `/docker-entrypoint-initdb.d/` 自动创建 4 个独立库与受限专用账户。
- **理由**：单机开发资源有限，单实例多库比同时启动 3 个独立的 Postgres 容器节省约 70% 的内存和磁盘 I/O。

### 2. 避免端口冲突的映射设计
- **决定**：
  - PostgreSQL: `${POSTGRES_PORT:-5432}:5432`
  - Temporal gRPC: `${TEMPORAL_PORT:-7233}:7233`
  - Temporal Web UI: `${TEMPORAL_UI_PORT:-8088}:8080` (避开 8080)
  - Keycloak: `${KEYCLOAK_PORT:-8080}:8080`
  - OpenBao: `${OPENBAO_PORT:-8200}:8200`
- **理由**：Keycloak 默认占用 8080，将 Temporal UI 移至 8088，同时全部支持通过 `.env` 覆写，最大程度规避宿主机端口冲突。

### 3. 持久化卷绑定至 `./data/storage/`
- **决定**：
  - PostgreSQL 数据目录: `./data/storage/postgres:/var/lib/postgresql/data`
  - OpenBao 数据目录: `./data/storage/openbao:/bao/data`
  - Temporal 状态数据: `./data/storage/temporal:/etc/temporal`
- **理由**：直接与上一步规划的 `data/storage/` 契约挂钩，配合 `data/.gitignore` 实现宿主机重启后的免配置自愈与安全。

## Risks / Trade-offs

- **[风险] 容器启动时依赖未就绪导致初始化报错** → **缓解方案**：在 Compose 中利用 `healthcheck` 探针（如 `pg_isready`）并在服务间声明 `depends_on: { service: healthy }`。
- **[风险] 宿主机现有端口被本地已安装服务占用** → **缓解方案**：所有宿主机监听端口统一采用 `${VAR:-DEFAULT}` 语法，开发者只需在 `.env` 中修改即可。
