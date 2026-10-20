# Proposal: Agent 多语言瞬态代码计算沙箱 (agent-multilang-execution-sandbox)

## Why

在 HarukazeCockpit 运维平台中，网络 Agent 与服务器 Agent 承担着海量设备日志提取、配置树比对、网络地址运算以及多协议脚本生成的复杂任务。为了保证 Agent 具备充足的自动化分析与计算能力，系统允许 Agent 编写并运行自定义自由脚本（如 Python 与 Bash）。
然而，若直接在部署 Cockpit 平台的宿主机或后台主进程内执行脚本，一旦大模型遭遇提示词注入（Prompt Injection）越狱或出现逻辑幻觉/抽风，极易对平台宿主机造成灾难性破坏（如清空磁盘、死循环消耗 CPU、扫描内网金库与数据库、甚至容器逃逸接管宿主机）。

因此，必须构建一套具备**硬件级隔离、断网、只读根文件系统、按 Agent 角色分层预装库、支持多语言批处理、以及跑完即焚特性的瞬态安全计算沙箱（Ephemeral Code Sandbox）**。同时，编写专门的系统架构设计文档并将沙箱调度与契约严谨融入现有 Part 文档体系中，严格不影响现有非沙箱逻辑。

## What Changes

- **分层沙箱容器镜像构建规范 (`src/docker-compose/sandbox/`)**：
  - `Dockerfile.base`：以极简 Linux 为底座，内置非特权无密码系统用户（`sandbox`, UID 10001），保留核心文本流工具（`grep`, `awk`, `sed`, `diff`），彻底移除一切网络工具（`curl`, `wget`, `nc`, `ssh` 等）与提权工具（`sudo`, `su`）。
  - `Dockerfile.network`：网络 Agent 专用衍生镜像，基于 base 预装网络解析与工程库（`netaddr`, `ciscoconfparse`, `textfsm`, `scapy` 离线分析等）。
  - `Dockerfile.server`：服务器 Agent 专用衍生镜像，基于 base 预装系统运维与配置解析库（`jinja2`, `pyyaml`, `tomli`, `pydantic`, `crontab` 语法校验器等）。
- **多语言驱动与瞬态安全沙箱服务 (`src/backend/app/services/sandbox/`)**：
  - **多语言驱动器 (`LanguageDriver`)**：支持 Python 3.12（启用 `-u` 无缓冲标准流）与 Bash（启用 `--noprofile --norc -e -o pipefail` 纯批处理非交互模式），统一抽象执行入参与输出回收。
  - **瞬态沙箱管理器 (`SandboxManager`)**：基于 Docker API 动态创建与拉起隔离微容器，强制落地防逃逸安全参数：
    - `network_mode: "none"`（全断网运行）；
    - `read_only: true`（根文件系统全只读）；
    - `tmpfs: {"/tmp": "size=64m", "/workspace": "size=128m"}`（内存写入，不落盘）；
    - `cap_drop: ["ALL"]` 与 `security_opt: ["no-new-privileges:true"]`（剥离一切特权）；
    - `pids_limit: 50`（防 Fork 炸弹）；
    - `mem_limit: "256m"`, `cpu_quota: 50000`（0.5 核配额，防烧 CPU/内存）；
    - `timeout: 15s`（硬超时 SIGKILL 强杀）；
    - `auto_remove: true`（跑完即焚销毁）。
  - **宿主机自保硬熔断器（Self-Target Invariant）**：动态绑定宿主机本地网卡与 Docker 网桥 IP，坚决拦截任何以宿主机为目标的内部渗透尝试。
  - **内存安全 I/O 管道**：零宿主机目录映射，输入通过 stdin/tmpfs 灌入，输出自动截断（最大 64KB）防止爆内存。
- **架构设计文档与系统 Part 体系融合**：
  - 新建专门架构设计文档：`docs/markdown/服务架构与本地部署/10-Agent多语言瞬态计算沙箱架构设计.md`，详述威胁模型、多语言隔离参数、I/O 契约与生命周期。
  - 融合 Part 体系文档：在 `docs/markdown/agent协作与模式切换/03-skills与MCP管理.md` 与 `docs/markdown/项目制作与编写过程.md` 中增补计算沙箱调度契约，严格保持沙箱无关内容的完整性。

## Capabilities

### New Capabilities

- `agent-execution-sandbox`: 覆盖分角色沙箱镜像规范、多语言（Python/Bash）执行驱动、瞬态微容器隔离参数矩阵、平台宿主机自保熔断机制、执行审计与输出截断规范。

### Modified Capabilities

<!-- 无现有主能力规范变更，现有底层设备适配网关、规则引擎与数据库持久化均保持向前兼容 -->

## Impact

- **Affected Code & Artifacts**:
  - `src/docker-compose/sandbox/`: 基础及角色衍生 Dockerfile。
  - `src/backend/app/services/sandbox/`: 沙箱服务核心代码（管理、驱动、Schema）。
  - `docs/markdown/服务架构与本地部署/10-Agent多语言瞬态计算沙箱架构设计.md`: 全新专门架构设计文档。
  - `docs/markdown/agent协作与模式切换/03-skills与MCP管理.md`: 融入 Agent 工具与沙箱调度契约。
  - `docs/markdown/项目制作与编写过程.md`: 在演进路线中增补沙箱安全分部。
- **Dependencies**: 使用原生 Docker Unix Socket / 异步 Docker API，不引入重依赖，不影响现有数据库与 OpenBao 运行。
- **Security & Stability**: 彻底封死大模型自由代码执行对宿主机、文件系统及内网服务的任何直接接触可能。
