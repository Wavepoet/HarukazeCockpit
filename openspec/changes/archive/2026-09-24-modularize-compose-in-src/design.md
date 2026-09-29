# Design

## Context

hzrukazeCockpit 目前已实现本地单体 Docker Compose 编排。为配合非自研第三方底座（PostgreSQL、Temporal、OpenBao、Keycloak）的高内聚管理，需要将编排迁移至 `src/docker-compose/`，并为每一个中间件独立划分专属子目录，配备各自的 Compose 片段与原生配置文件。详见 `proposal.md`。

## Goals / Non-Goals

**Goals:**
- 将编排中心迁入 `src/docker-compose/`，彻底退役 `deploy/` 目录。
- 实现 4 大中间件按服务解耦：
  - `postgres/`：包含 `compose.yaml`、`init-db.sh`（多库初始化）与 `postgresql.conf`（数据库优化）。
  - `temporal/`：包含 `compose.yaml`（Server + UI）与 `dynamicconfig.yaml`（集群动态限流）。
  - `openbao/`：包含 `compose.yaml` 与 `bao.hcl`（非内存 dev 模式的持久化配置）。
  - `keycloak/`：包含 `compose.yaml` 与 `keycloak.conf`（身份中心配置）。
- 利用 Compose `include` 在 `src/docker-compose/compose.yaml` 统一组装，并通过根目录 `compose.yaml` 暴露全局启动入口。
- 所有数据卷严格持久化至宿主机 `./data/storage/...`，共享网络连接于 `hzrukaze-network`。

**Non-Goals:**
- 不在此变更中启动并长驻运行全部容器（仅交付并验证编排与配置有效性）。
- 不在此变更中修改自研前后端代码（`src/backend/`、`src/frontend/`）。

## Decisions

### 1. 采用 Compose 原生 `include` 实现模块化拆分
- **决定**：主编排文件 `src/docker-compose/compose.yaml` 使用 `include:` 语法分别载入 `postgres/compose.yaml`、`temporal/compose.yaml`、`openbao/compose.yaml`、`keycloak/compose.yaml`。
- **理由**：相较于传统庞大的单体 YAML，`include` 允许各子系统自成闭环；开发者在子目录中可单独启动单个服务，且各服务的相对路径均以自己的子目录为基准进行解析。

### 2. 相对路径与卷挂载设计
- **决定**：由于子目录处于 `src/docker-compose/<service>/`（3 层深度），子服务的挂载路径统一指向 `../../../data/storage/<service>`。在主入口和各子服务独立运行时，路径解析均能正确命中项目根目录下的 `data/storage/`。
- **理由**：保证即使在子目录下单兵启动容器，数据也能准确落盘到统一的本地 `./data/storage/`，不丢失、不分裂。

### 3. 各中间件专属配置文件的落地内容
- **PostgreSQL (`postgresql.conf`)**：声明基础并发连接数（`max_connections = 100`）、共享缓冲区、客户端字符集编码与日志格式。
- **Temporal (`dynamicconfig.yaml`)**：配置开发环境任务并发、轮询优化与命名空间默认属性。
- **OpenBao (`bao.hcl`)**：配置本地文件存储后端（`path = "/bao/data"`）、关闭 TLS 的局域网监听与 UI 开关，摆脱临时内存 dev 模式。
- **Keycloak (`keycloak.conf`)**：声明数据库驱动为 Postgres、启用健康检查与指标、规范日志级别。

### 4. 共享网络拓扑
- **决定**：主编排与所有子 Compose 文件均声明：
  ```yaml
  networks:
    hzrukaze-net:
      name: hzrukaze-network
  ```
- **理由**：当开发者单独启动 `postgres`，再单独启动 `temporal` 时，二者均加入同名网络 `hzrukaze-network`，跨子目录的容器依然能通过容器名相互通信解析。

## Risks / Trade-offs

- **[风险] 嵌套 include 导致环境变量在子模块中遗漏** → **缓解方案**：在 `src/docker-compose/compose.yaml` 与各子 `compose.yaml` 中，均通过 `env_file: [ ../.env, .env ]` 或默认值语法保底。
- **[风险] 废弃原 `deploy/` 导致遗留冗余文件** → **缓解方案**：在变更任务清单中明确纳入对原 `deploy/` 目录的清理与移除步骤。
