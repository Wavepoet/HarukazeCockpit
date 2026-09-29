# Proposal

## Why

目前 hzrukazeCockpit 的本地 Docker Compose 编排文件采用单体文件形式置于 `deploy/docker-compose/` 中。随着后续开发深入，非自研第三方底座（PostgreSQL、Temporal、OpenBao、Keycloak）需要各自独立的配置文件（如数据库调优配置、Temporal 动态流控配置、OpenBao HCL 策略配置、Keycloak 启动配置）。为了提升工程内聚度并使非自研基础设施与自研代码共同纳管于 `src/`，需要将 Docker Compose 编排体系重构迁移至 `src/docker-compose/`，并实现按服务解耦的模块化结构（每个服务拥有独立子目录、独立 Compose 片段及专属配置文件，通过 Compose `include` 统一聚合）。

## What Changes

- **迁移并重构基础设施编排空间**：
  - 将所有本地非自研服务编排由 `deploy/docker-compose/` 迁移至 `src/docker-compose/`。
  - 废弃/移除过时的 `deploy/` 目录结构。
- **服务级模块化解耦与独立配置文件引入**：
  - **`src/docker-compose/postgres/`**：独立 `compose.yaml`，包含多库初始化 `init-db.sh` 与数据库优化配置 `postgresql.conf`。
  - **`src/docker-compose/temporal/`**：独立 `compose.yaml`（编排 Temporal Server 与 Temporal UI），并提供集群动态流控配置 `dynamicconfig.yaml`。
  - **`src/docker-compose/openbao/`**：独立 `compose.yaml`，提供非临时 dev 模式的生产级配置文件 `bao.hcl`。
  - **`src/docker-compose/keycloak/`**：独立 `compose.yaml`，提供初始运行配置 `keycloak.conf`。
- **总入口与跨服务网络编排**：
  - 在 `src/docker-compose/compose.yaml` 中利用 Docker Compose 原生 `include` 聚合上述 4 个独立子服务。
  - 维护统一的集中环境变量模版 `src/docker-compose/.env.example`。
  - 更新项目根目录 `compose.yaml` 指向 `src/docker-compose/compose.yaml`。
- **规范与门户文档同步**：
  - 同步更新主规格 `docker-compose-infra` 与 `project-structure`。
  - 更新根目录 `README.md` 中的目录拓扑与快速启动指南。

## Capabilities

### New Capabilities
<!-- 无新增能力，均在现有规格上演进 -->

### Modified Capabilities
- `docker-compose-infra`: 修改基础设施编排结构要求，明确中间件服务按独立子目录与配置文件组织在 `src/docker-compose/` 下，并通过 `include` 机制聚合。
- `project-structure`: 修改目录规范要求，将 `src/docker-compose/` 纳入 `src/` 结构规范，并移除已废弃的根目录 `deploy/`。

## Impact

- **部署产物与路径变更**：原 `deploy/docker-compose/` 迁移并拆分至 `src/docker-compose/` 下的各个子目录，根目录 `compose.yaml` 引入路径同步调整。
- **运维与单测体验**：各中间件支持独立进入子目录启动调试，亦支持根目录一键全量启动。
- **规范契约**：`docker-compose-infra` 与 `project-structure` 规格更新生效。
