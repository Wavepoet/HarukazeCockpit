# Tasks

## 1. 模块化中间件配置与 Compose 片段构建 (Modular Service Configs)

- [x] 1.1 创建 `src/docker-compose/postgres/` 目录，编写服务专属 `compose.yaml`、配置 `init-db.sh`（多库初始化）与优化配置 `postgresql.conf`，验证 PG 独立配置完整
- [x] 1.2 创建 `src/docker-compose/temporal/` 目录，编写服务专属 `compose.yaml`（声明 Server 与 UI）与集群配置 `dynamicconfig.yaml`，验证 Temporal 独立配置完整
- [x] 1.3 创建 `src/docker-compose/openbao/` 目录，编写服务专属 `compose.yaml` 与文件持久化配置 `bao.hcl`，验证 OpenBao 独立配置完整
- [x] 1.4 创建 `src/docker-compose/keycloak/` 目录，编写服务专属 `compose.yaml` 与运行参数配置 `keycloak.conf`，验证 Keycloak 独立配置完整

## 2. 聚合入口、环境变量及历史目录清理 (Master Aggregation & Cleanup)

- [x] 2.1 编写 `src/docker-compose/compose.yaml`（使用 `include` 聚合上述 4 个子服务）及集中环境变量模版 `src/docker-compose/.env.example`，验证聚合定义无误
- [x] 2.2 更新根目录 `compose.yaml` 指向 `src/docker-compose/compose.yaml`，并清理废弃的历史目录 `deploy/`，验证目录树规范整洁
- [x] 2.3 更新根目录 `README.md`，同步反映 `src/docker-compose/` 模块化架构拓扑与快速启动指南，验证文档描述准确

## 3. 全量解析与语法验证 (Verification)

- [x] 3.1 分别对各个子模块运行 `docker compose config`，验证每个第三方服务均支持独立解析与按需启动
- [x] 3.2 在项目根目录运行 `docker compose config`，验证全局聚合后的完整容器拓扑、共享网络与数据卷映射准确生效
