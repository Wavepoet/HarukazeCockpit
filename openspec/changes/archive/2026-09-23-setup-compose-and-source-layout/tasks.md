# Tasks

## 1. 源码与测试工作区规范落地 (Project Structure & Workspace)

- [x] 1.1 创建 `src/backend/` 与 `src/frontend/` 目录结构并放置 `.gitkeep`，验证目录树符合规范且被 Git 正确识别
- [x] 1.2 创建顶层 `tests/` 目录结构并放置 `.gitkeep`，验证自动化测试工作空间就绪且符合扁平化目录规范

## 2. Docker Compose 基础设施套件实现 (Docker Compose Infrastructure)

- [x] 2.1 编写 `deploy/docker-compose/init-db.sh` 数据库多逻辑库自动初始化脚本（自动建立 `hzrukaze_core`、`temporal`、`temporal_visibility`、`keycloak` 数据库及授权），并赋予执行权限，验证语法与建库逻辑完整
- [x] 2.2 编写 `deploy/docker-compose/.env.example` 环境变量模版，参数化声明各服务端口（Postgres 5432、Temporal 7233、Temporal UI 8088、Keycloak 8080、OpenBao 8200）与开发凭据，验证无敏感信息硬编码
- [x] 2.3 编写 `deploy/docker-compose/compose.yaml` 编排配置，声明 PostgreSQL 16、Temporal Server、Temporal Web UI、OpenBao 与 Keycloak 服务、健康检查探针及挂载至 `./data/storage/...` 的持久化卷，验证服务定义完整
- [x] 2.4 在项目根目录提供 `compose.yaml` 入口文件指向 `deploy/docker-compose/compose.yaml`，验证在根目录执行 `docker compose config` 可直接解析

## 3. 编排语法与规范全量校验 (Verification & Documentation)

- [x] 3.1 运行 `docker compose -f deploy/docker-compose/compose.yaml config` 校验所有中间件编排语法与环境变量插值有效性
- [x] 3.2 校验根目录 `README.md` 中的目录拓扑与快速部署指南，确保 `src/`、`tests/`、`deploy/` 说明及 Docker Compose 启动说明准确无误
