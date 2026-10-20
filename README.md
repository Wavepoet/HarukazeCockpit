# HarukazeCockpit

<p align="center">
  <img src="./src/frontend/logo/HarukazeCockpit.svg" alt="HarukazeCockpit Logo" width="360" />
</p>

<p align="center">
  <strong>智能多 Agent 运维驾驶舱与基础设施编排协同平台</strong>
</p>

---

## 项目简介

**HarukazeCockpit** 是一套面向企业级混合基础设施（Linux 服务器集群 + 各品牌网络设备）的智能运维控制中心。平台融合了 Web 交互座舱、多 Agent 专业协同、Temporal 持久化长任务编排及毫秒级安全审计拦截网关，实现全链路免客户端（Agentless）的安全自治与人机协同。

---

## ⚡ 快速上手 (Quick Start)

### 1. 迁移与环境极速体检 (可选/推荐)
在新设备克隆仓库后，仅需 1 秒即可快速检测环境依赖与端口占用，确保平滑迁移：

```bash
./doctor.sh
```

若需在新设备启动后验证全链路健康状态，可运行秒级冒烟测试：
```bash
./doctor.sh --smoke
```

### 2. 一键全栈启动 (具备开箱自愈能力)
在项目根目录下直接运行一键启动脚本，系统将**自动检测并补齐缺失的前端依赖环境 (`npm install`)**、初始化存储卷读写权限、拉起 Docker 容器集群（PostgreSQL、OpenBao、Temporal）、执行数据库版本迁移，并启动 FastAPI 与 Vite：

```bash
./start.sh
```

启动完成后即可直接访问：
* **🌐 Web 智能驾驶舱**：[http://localhost:5173](http://localhost:5173)
* **📖 后端 API 交互文档 (Swagger)**：[http://localhost:8000/docs](http://localhost:8000/docs)
* **🩺 系统健康探测**：[http://localhost:8000/api/v1/health](http://localhost:8000/api/v1/health)
* **⏱️ Temporal 控制台**：[http://localhost:8088](http://localhost:8088)

### 3. 系统登录与账号管理 (Authentication & Accounts)
系统具备开箱即用的多账号鉴权与权限体系，向外开放的 REST API 及 Web 控制台均受保护：
* **登录入口**：启动前后端后，访问 [http://localhost:5173](http://localhost:5173) 即可进入纯白极简红影登录界面。
* **默认初始管理员账号**：
  * **用户名**：`admin`
  * **初始密码**：`Admin@Hzrukaze2026!`
* **管理员密码自定义与离线重置**：
  * **启动预设**：支持在 `.env` 或环境变量中通过 `INITIAL_ADMIN_USERNAME` 与 `INITIAL_ADMIN_PASSWORD` 自定义初始凭据，启动时会自动单向哈希存库，明文绝不落盘。
  * **离线密码重置**：如果遗忘密码，可在后端使用离线 CLI 命令进行重置：
    ```bash
    uv run python -m app.cli.reset_admin -u admin -p "新管理员密码123!"
    ```
* **密码强度与 Token 策略**：
  * **密码强度**：默认强制 6 位以上且包含大写字母、小写字母、数字及特殊符号（可在配置中修改正则表达式，注释/置空则无强度限制）。
  * **Token 周期**：JWT 令牌默认有效期为 2 小时（可通过 `ACCESS_TOKEN_EXPIRE_MINUTES` 自定义）。
  * **精细化改密权限控制**：管理员可在系统设置中管理账号（创建账号、重置密码、删除账号），并可对**每个用户独立配置「允许用户修改密码」**（参考 Windows 本地用户管理器机制）。
* **公共注册策略**：系统为受限内部基础设施平台，严禁并完全关闭外部注册功能。

### 4. 切换 Mock / Live 模式
* 系统默认优先提供 **Mock 本地虚拟环回演示模式**，开箱即可体验所有图表交互、双 Agent 协同与命令防御拆弹效果。
* 若要切换到 **Live 真实直连模式**，只需进入 Web 界面的左侧 **设置 (Settings)** 页面，将“运行模式”切换为 **Live 网关直连模式** 即可实时加载真实的 PostgreSQL 数据库资产、安全规则与 Web-PTY 终端会话。

### 5. 一键停止与资源清理
需要暂停服务或释放端口时，在根目录下运行停止脚本：

```bash
./stop.sh
```
该脚本将优雅终止后台运行的前后端进程，释放 8000 与 5173 端口，并安全挂起基础设施容器。

---

## 核心架构特性

1. **零侵入与免客户端（Agentless / Zero-Footprint）**
   * **Linux 服务器**：完全依赖原生 OpenSSH 与发行版标准软件源（`apt`/`dnf`/`yum`），平台自研适配层下沉交互复杂度与 Python 单行安全管道。
   * **网络设备**：直连交换机与路由器原生通道（SSH CLI、NETCONF、RESTCONF、设备专有 REST API、SNMP），内置 AAA 提权与 PTY 消分页状态机。
2. **多 Agent 专业协同与模式切换**
   * **单 Agent 模式**：同一 AI 维持连续全局对话与设备状态理解。
   * **双 Agent 模式**：网络 Agent（基准赤红标）与服务器 Agent（冷调品红标）分别承担专业领域配置，通过共享方案与任务图异步协同。
3. **Temporal 工作流状态机与分布式 Saga（长任务持久化）**
   * **断点自愈与无超时长挂起**：任务支持后台长期运行，即使经历中间服务重启或人工长达数天跨天等待，工作流状态不丢失、不产生重复副作用。
   * **人机协同与容量背压驱逐**：审批等待采用 `TEMPORAL_MAX_PENDING_APPROVALS`（默认 200）背压限额，超限按 FIFO 自动将最旧工单优雅标记为 `EXPIRED` 归档。
   * **防漂移二次核验**：审批信号唤醒后自动触发二次快照哈希比对，若环境发生非预期变动则立即以 `DRIFT_ABORT` 安全阻断。
   * **操作员前置确认的 Saga 补偿**：执行失败时现场冻结并发出告警，**严禁盲目自动回滚**，必须等待操作员明确发送 `confirm_rollback` 确认信号后才启动逆向补偿。
   * **两级级联回滚与熔断维护锁定**：网络设备优先下发整机 `configure replace` 覆盖；不可用时自动降级调用沙箱生成逆向 `no` 脚本；双重失败时熔断标记 `COMPENSATE_FAILED` 并将设备置为 `maintenance` 维护锁定。
4. **两道硬性安全防线与轻量规则引擎**
   * **代码生成期**：纯代码静态审计层，扫描配置文本与自动化脚本的基线合规性。
   * **命令下发期**：连接授权监控层，微秒级匹配黑白名单与高危指令，支持一键挂起进入 Web 人工审批闭环。
   * **双模存储与离线演练**：PostgreSQL 数据库表与磁盘 YAML 规则目录双模互转，支持 Web 表格行内编辑与 GitOps 审查，配套零副作用 `DryRunService` 沙箱预演。
5. **Agent 瞬态计算沙箱（SandboxExecutionService）**
   * **微容器物理强隔离**：基于本地 Docker Engine UDS 动态拉起轻量 Alpine 微容器，开启全只读根文件系统、彻底禁用网络（`network_disabled=True`）、跑完即焚销毁。
   * **角色化预装环境**：网络 Agent 镜像按需预置 `ciscoconfparse`、系统 Agent 镜像预装 `psutil`，满足专业脚本解析需求。
   * **硬超时熔断与安全边界**：内置 15s 硬超时强杀机制与 CPU/内存软硬限额，彻底封堵命令越狱、死循环与宿主机渗透风险。
6. **设备状态快照与纯文件驱动采集器（SnapshotCollectorService & Collector Templates）**
   * **纯文件驱动与即时热加载（File-First & Hot-Reload）**：基于根目录 `collectors/` 下的声明式 YAML 模板实现“配置即代码”（Configuration-as-Code）。支持随时新增、编辑采集器文件，无状态按需扫描机制确保秒级免重启热更新。
   * **完整模式与优雅默认值（Style B Schema）**：每条命令支持独立设置 `timeout_sec`（默认 30s）、`is_critical` 关键阻断标识（默认 true）与功能描述，模板名称优先遵循文件内部 `name` 属性，缺省时自动回退为文件名。
   * **显式设备绑定与留空静默免采集（Safe Skip-on-Blank）**：严格遵从 Agentless 零侵入准则，未配置采集模板的设备严格静默跳过采集（标记为 `SKIPPED`），绝不盲目下发试探性查看指令。
   * **Web 驾驶舱实时命令预览**：设备连接弹窗动态拉取后端模板，选择时即时渲染等宽字体的命令集清单、超时时间与 Critical 徽章。
   * **双态存证解耦**：原始配置与巡检快照统一持久化于本地专用目录（`data/snapshots/{device_id}/`），关系库仅存元数据与 SHA-256 内容摘要，杜绝大文本冲击数据库性能。
7. **极简高效的视觉座舱（Cockpit HUD）**
   * **纯黑白灰基底**：页面容器杜绝大面积彩色，避免视觉疲劳。
   * **多梯度红色阶**：以 `#bc0000` 核心红为基准，朱红、品红、酒红、珊瑚红精准承担状态与角色标识。


---

## 项目工程目录结构

```text
HarukazeCockpit/
├── src/                        # [核心源码与工程空间]
│   ├── backend/                # Python + FastAPI 后端服务 (基于 uv 管理)
│   │   ├── alembic/            # 数据库结构版本演进与迁移脚本
│   │   └── app/                # 后端核心业务与技术模块
│   │       ├── adapters/       # 原生多协议设备适配器与网关 (Linux SSH/PTY/管道, 网络SSH AAA提权消分页)
│   │       ├── api/            # REST API 控制器与版本路由 (FastAPI v1)
│   │       ├── core/           # 全局配置 (Pydantic Settings)、常量与日志配置
│   │       ├── db/             # 异步数据库引擎基类与会话管理 (SQLAlchemy AsyncEngine)
│   │       ├── models/         # 核心持久化 ORM 数据模型 (设备资产、安全规则、命令审计)
│   │       ├── rules/          # 轻量规则引擎中枢 (正则索引池、YAML文件仓储、双模同步、离线Dry-Run)
│   │       ├── services/       # 领域业务服务层 (Agent计算沙箱、状态快照采集器、凭据金库集成)
│   │       ├── temporal/       # Temporal 长任务编排中枢 (工作流状态机、原子Activities、双轨Worker)
│   │       └── main.py         # FastAPI 应用工厂入口与生命周期管理 (支持内嵌 Worker 协程)
│   ├── docker-compose/         # 基础设施容器编排空间 (模块化单机集群)
│   │   ├── keycloak/           # Keycloak 统一身份认证与单点登录
│   │   ├── openbao/            # OpenBao 安全凭据金库
│   │   ├── postgres/           # PostgreSQL 16 数据库集群
│   │   ├── temporal/           # Temporal 编排引擎与 Web 控制台
│   │   ├── compose.yaml        # 聚合编排入口 (通过 include 挂载各子服务)
│   │   └── .env.example        # 端口与环境变量配置模版
│   └── frontend/               # Web 驾驶舱前端工程 (Vue3/TypeScript/TailwindCSS)
│       └── logo/               # [品牌视觉资产] 官方矢量标与 Favicon
│
├── collectors/                 # [纯文件驱动采集器模板] 声明式巡检 YAML 模板库 (支持动态免重启热加载)
│   ├── cisco-default.yaml      # 思科网络设备基线巡检模板
│   ├── huawei-default.yaml     # 华为网络设备基线巡检模板
│   └── linux-default.yaml      # Linux 主机基线巡检模板
│
├── tests/                      # [自动化测试套件] 全量单元、安全与集成测试 (114 项测试全覆盖)
│
├── data/                       # [本地持久化与审计存证中心]
│   ├── logs/                   # 设备原始交互会话流持久化存证 (按 device_id 分类落盘)
│   ├── reports/                # 巡检报告与自动化验收成果
│   ├── snapshots/              # 设备配置变更前后快照 (SHA-256 存证用于对比与回滚)
│   └── storage/                # 本地容器数据卷持久化目录 (Postgres / OpenBao / Temporal)
│
├── docs/                       # [系统文档与设计空间]
│   ├── diagrams/               # 架构拓扑图、交互流程图与前端原型 (.dio)
│   ├── markdown/               # 详细业务架构方案与视觉设计规范
│   └── tests_log/              # 阶段性质量测评、缺陷排查与审计归档报告
│
├── rules/                      # [轻量规则库] 磁盘规则文件仓储 (File Store)
│   ├── code/                   # 纯代码与静态配置审计规则
│   └── command/                # 实时命令拦截与安全策略规则 (Linux/网络设备宽松基线规则)
│
├── openspec/                   # [OpenSpec 规范体系] 规范契约、变更提案与历史归档
│   ├── changes/                # 变更提案演进与已归档记录
│   └── specs/                  # 已生效的持久化主能力规范 (Main Specs)
│
├── compose.yaml                # [容器运行总入口] 单机 Docker Compose 运行环境入口
└── README.md                   # 统一门户与技术导航
```

---

## 🛠️ 采集器模板与动态热加载 (Collector Templates)

平台全面支持 **纯文件驱动（Configuration-as-Code）+ 动态热加载（Hot-Reload）** 的基础设施状态巡检体系：

### 1. 模板存放路径与 GitOps 纳管
所有采集器模板以 `.yaml` / `.yml` 格式存放于项目顶层 [`collectors/`](./collectors/) 目录。运维工程师可直接使用版本控制工具（GitOps）纳入版本管理，或在宿主机上通过常用编辑器随时创建、修改模板文件。

### 2. 模板格式定义 (完整模式 / 风格 B)
```yaml
name: custom-linux-security          # 模板唯一标识 (可选，未指定时自动回退为文件名)
platform: linux                      # 目标平台标识 (linux, cisco_ios, huawei_vrp 等)
description: Linux 主机安全与基线巡检模板  # 模板描述
default_timeout_sec: 30              # 缺省超时时间 (默认 30 秒)
commands:
  - command: ip a && ip route        # 待执行的巡检查看指令
    timeout_sec: 15                  # 单命令超时限制
    is_critical: true                # 是否为关键命令 (失败时是否阻断后续流程)
    description: 查看网卡配置与内核路由
  - command: df -h                   # 极简模式：缺省自动填充默认超时与关键标识
```

### 3. 动态热加载特性
* **无状态实时加载**：后端服务通过 `CollectorTemplateManager` 在接收 API 查询或触发工作流巡检时按需即时解析，**无需重启任何后台服务或容器**，保存文件后立即生效。
* **容错与回退机制**：单个 YAML 文件语法错误时将记录警告日志并优雅跳过，绝不会导致系统宕机；命令属性缺省时自动补充系统默认值（30s 超时、Critical）。
* **Web HUD 联动与命令预览**：在 Web 驾驶舱的设备连接抽屉中，系统动态拉取可用模板列表；选择模板后即刻渲染等宽字体的完整命令序列与超时参数，便于操作员在执行前核对巡检动作。
* **未配置留空免采集**：设备属性未绑定采集模板时，系统严格遵守 `skip-on-blank` 铁律，不向设备下发任何多余命令。

---

## 本地基础设施启动与服务运行

项目提供开箱即用的模块化单机容器化基础设施底座（PostgreSQL 16 多逻辑库、Temporal Server & Web UI、OpenBao 凭据金库、Keycloak 统一身份认证）：

### 1. 基础设施容器集群启动 (Docker Compose)
1. **环境配置准备**：
   ```bash
   cp src/docker-compose/.env.example .env
   ```
2. **编排语法与端口校验**：
   ```bash
   docker compose config
   ```
3. **启动基础设施服务栈**：
   - **全局一键启动**：
     ```bash
     docker compose up -d
     ```
   - **按需单服务启动 (例: 仅启动数据库)**：
     ```bash
     docker compose -f src/docker-compose/postgres/compose.yaml up -d
     ```
4. **服务监听与控制台索引**：
   - **PostgreSQL 16**: `localhost:5432` (自动执行 `init-db.sh` 初始化 `hzrukaze_core`、`temporal`、`temporal_visibility`、`keycloak` 独立库及账户，支持 `postgresql.conf` 调优)
   - **Temporal Server (gRPC)**: `localhost:7233` (搭载 `dynamicconfig.yaml` 动态流控)
   - **Temporal Web UI**: `http://localhost:8088`
   - **OpenBao 凭据金库**: `http://localhost:8200` (加载持久化 `bao.hcl` 存储配置)
   - **Keycloak 身份认证**: `http://localhost:8080` (加载 `keycloak.conf` 运行配置)
   - **数据持久化**: 全部持久化数据卷安全隔离于本地 `./data/storage/...` 目录。

### 2. 后端服务与长任务 Worker 运行
进入后端工作空间：
```bash
cd src/backend
uv sync --all-extras
```

- **启动 FastAPI Web API 服务**：
  ```bash
  uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
  ```
- **启动 Temporal 长任务 Worker**：
  - **模式 A (生产推荐：独立多进程 Worker)**：
    ```bash
    uv run python -m app.temporal.worker
    ```
  - **模式 B (开发推荐：单终端 Lifespan 内嵌 Worker)**：
    ```bash
    EMBEDDED_WORKER=true uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
    ```

### 3. 全量自动化测试运行
```bash
# 执行全部 114 项单元、适配器、规则引擎、计算沙箱、状态快照与采集器模板测试
uv run pytest ../../tests/
```

---

## 架构文档导航

所有详细技术方案与研发推进实录归档于 `docs/markdown/` 与 `docs/diagrams/` 目录：

### 0. 研发推进与制作全流程实录
* [项目制作与编写过程 (Part 0 ~ Part 6 架构演进与研发实录)](./docs/markdown/项目制作与编写过程.md)

### 1. 服务架构与本地部署
* [01-自研边界与服务分工](./docs/markdown/服务架构与本地部署/01-自研边界与服务分工.md)
* [02-长任务与恢复机制](./docs/markdown/服务架构与本地部署/02-长任务与恢复机制.md)
* [03-身份授权与模型出口](./docs/markdown/服务架构与本地部署/03-身份授权与模型出口.md)
* [04-数据仓库与监控](./docs/markdown/服务架构与本地部署/04-数据仓库与监控.md)
* [05-Docker Compose 部署要求](./docs/markdown/服务架构与本地部署/05-Docker-Compose部署要求.md)
* [06-依据与待决事项](./docs/markdown/服务架构与本地部署/06-依据与待决事项.md)
* [07-标准业务 API 与后端框架](./docs/markdown/服务架构与本地部署/07-标准业务API与后端框架.md)
* [08-命令监控与代码审计规则引擎](./docs/markdown/服务架构与本地部署/08-命令监控与代码审计规则引擎.md)
* [09-Web 前端设计与视觉规范](./docs/markdown/服务架构与本地部署/09-Web前端设计与视觉规范.md)
* [10-Agent 多语言瞬态计算沙箱架构设计](./docs/markdown/服务架构与本地部署/10-Agent多语言瞬态计算沙箱架构设计.md)
* [11-设备状态快照采集器与自定义命令集设计](./docs/markdown/服务架构与本地部署/11-设备状态快照采集器与自定义命令集设计.md)
* [12-Temporal 工作流状态机与 Saga 补偿设计](./docs/markdown/服务架构与本地部署/12-Temporal工作流状态机与Saga补偿设计.md)
* [13-账号管理与鉴权机制设计](./docs/markdown/服务架构与本地部署/13-账号管理与鉴权机制设计.md)
* [Part-1: 业务数据模型与异步持久化层开发与对接指南](./docs/markdown/服务架构与本地部署/Part-1-业务数据模型与异步持久化层开发与对接指南.md)
* [Part-2: 设备免客户端多协议适配层开发与对接指南](./docs/markdown/服务架构与本地部署/Part-2-设备免客户端多协议适配层开发与对接指南.md)
* [Part-3: 规则引擎与其他模块集成对接指南](./docs/markdown/服务架构与本地部署/Part-3-规则引擎与其他模块集成对接指南.md)

### 2. Agent 协作与模式切换
* [01-模式与职责](./docs/markdown/agent协作与模式切换/01-模式与职责.md)
* [02-双 Agent 协作](./docs/markdown/agent协作与模式切换/02-双Agent协作.md)
* [03-Skills 与 MCP 管理](./docs/markdown/agent协作与模式切换/03-skills与MCP管理.md)

### 3. 可视化设计与架构图
* [web前端页面.dio](./docs/diagrams/web前端页面.dio)：前端页面流转与交互组件规划
* [服务架构图.dio](./docs/diagrams/服务架构图.dio) / [架构图-2.dio](./docs/diagrams/架构图-2.dio)：后端服务与底层组件拓扑
* [流程图.dio](./docs/diagrams/流程图.dio)：任务推进与审批流程图

### 4. 质量测评与测试日志
* [2026-09-24 阶段性测试与缺陷排查报告 (一测)](./docs/tests_log/2026-09-24-phase-1-milestone-test-report.md)：基础设施、多协议适配器与持久化模型全面质量与安全排查归档

---

## 品牌与 Logo 资产

项目官方视觉资产归档于 [`src/frontend/logo/`](./src/frontend/logo) 目录：
* `src/frontend/logo/HarukazeCockpit.svg`：暗色背景主导航矢量标
* `src/frontend/logo/HarukazeCockpit-白色背景.svg`：浅色背景主导航矢量标
* `src/frontend/logo/hzrukaze.svg`：核心风向多面罗盘图标（Favicon / 折叠标）
* `src/frontend/logo/HarukazeCockpit-2-白色背景.svg`：全景品牌标
