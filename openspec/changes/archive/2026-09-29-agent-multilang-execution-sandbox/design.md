# Design: Agent 多语言瞬态代码计算沙箱 (agent-multilang-execution-sandbox)

## Context

在 HarukazeCockpit 架构中，网络 Agent 与服务器 Agent 负责高复杂度的混合多设备运维任务，具备编写与执行自由脚本（Python、Bash）的需求以完成复杂日志提取、Diff 计算与配置验证。目前系统具备设备适配网关 (`DeviceAdapterGateway`)、规则引擎 (`RuleEngine`) 与 OpenBao 凭据金库，但缺乏运行 AI 生成脚本的受控环境。

本设计旨在实现一个具备物理断网、只读文件系统、资源严格受限、按角色定制依赖、跑完即焚的瞬态安全计算沙箱系统，同时编写专门的系统架构设计文档并沉淀融入现有 Part 文档体系。

## Goals / Non-Goals

**Goals:**
- 提供分层 Dockerfile 构建规范（`base` 基础安全层、`network` 网络分析衍生层、`server` 系统运维衍生层）。
- 提供多语言安全驱动器 (`LanguageDriver`)，标准化执行 Python 3.12（`-u` 无缓冲）与 Bash（`--noprofile --norc -e -o pipefail` 纯批处理）。
- 基于 Docker Engine REST API (通过 `httpx` UDS 通信) 实现异步 `SandboxManager`，强制落地全只读、断网、无特权、资源配额限制与 15 秒超时 SIGKILL。
- 建立宿主机自保硬熔断器（`SelfTargetFilter`），自动绑定宿主机所有网卡及 Docker 网桥 IP，彻底杜绝回环与内网反向探测。
- 零宿主机卷挂载，通过内存 stdin 与 tmpfs 注入数据，捕获并在 64KB 处自动截断 stdout/stderr。
- 编写专门架构文档 `docs/markdown/服务架构与本地部署/10-Agent多语言瞬态计算沙箱架构设计.md`，并在 `03-skills与MCP管理.md` 与 `项目制作与编写过程.md` 中增补沙箱契约（保持沙箱无关内容严格不变）。

**Non-Goals:**
- 不支持沙箱内部交互式 PTY / TTY 会话（仅支持非交互批处理）。
- 不支持沙箱容器跨任务持久化（每次执行均为独立、全新的瞬态容器，跑完即焚）。
- 不修改现有 Part 1~3 的核心数据库结构、设备执行网关或规则引擎核心业务流程。

## Decisions

### 1. 分层镜像体系 vs 单一庞大镜像
- **选型**：多阶段继承分层镜像架构（`Dockerfile.base` -> `Dockerfile.network` & `Dockerfile.server`）。
- **理由**：基础镜像统一做安全裁剪（移除网络工具、剥离 root 权限、预置 `sandbox` 用户及文本流工具），衍生镜像各司其职（网络镜像安装 `netaddr`/`ciscoconfparse`/`textfsm`，服务器镜像安装 `jinja2`/`pyyaml`/`tomli`）。启动迅速，依赖清晰。
- **替代方案**：单一大全镜像包罗万象，但镜像体积庞大，冷启动开销高，违反最小权限原则。

### 2. 基于 `httpx` UDS 直接调用 Docker REST API vs 引入第三方 SDK (`docker-py`)
- **选型**：使用已有的 `httpx.AsyncClient` 配合 `AsyncHTTPTransport(uds="/var/run/docker.sock")`。
- **理由**：HarukazeCockpit 后端已全面异步化且依赖 `httpx`。直接调用 Docker 标准 REST API（`/containers/create`, `/containers/{id}/start`, `/containers/{id}/wait`）轻量透明，无需引入沉重的同步阻塞式 `docker-py` 依赖。
- **替代方案**：使用 `subprocess.run(["docker", "run", ...])`，难以精细控制容器生命周期与异步流收集，容易造成进程僵死。

### 3. 内存流式 I/O vs 宿主机磁盘卷映射
- **选型**：纯内存传输。脚本内容与输入数据通过内存 tmpfs 写入或通过 stdin 管道灌入容器，输出通过标准流读取。
- **理由**：不涉及宿主机任何文件路径的挂载（`bind mounts` 为空），彻底根除路径穿越、文件覆写与宿主机垃圾落盘问题。
- **替代方案**：在宿主机 `/tmp` 创建临时目录挂载进容器。存在并发目录冲突、清理遗漏以及潜在的软链接攻击风险。

### 4. 平台自保硬熔断器（Self-Target Invariant）
- **选型**：在沙箱服务及执行网关层动态扫描 `socket.gethostbyname_ex`、本地物理接口与 `docker0` 网桥 IP，若发现 AI 脚本或请求中携带该类 IP，一票否决。
- **理由**：防御 AI 抽风的核心在于“自保”。即使脚本包含针对本机的探测，前置层直接抛出 `SelfTargetViolationError`，绝不启动容器。

## Risks / Trade-offs

- **[Docker Socket 权限暴露风险]** → 后端服务持有 Docker Socket 连接权，但沙箱容器内部绝对不挂载任何 Socket；沙箱是完全封闭的叶子节点，无法反向操作 Docker。
- **[冷启动延迟]** → 首次启动容器如果需要下载镜像会耗时。缓解方案：在 Docker Compose 初始化和部署引导阶段预先构建/拉取这三个镜像。
- **[内存/CPU 资源耗尽与死循环]** → AI 运行死循环或超大内存脚本。缓解方案：容器级别强制 `pids_limit=50`, `mem_limit=256m`, `cpu_quota=50000`, 并在 15 秒后强制 SIGKILL。
- **[输出日志爆内存]** → 脚本输出百万行字符串。缓解方案：内存收集器在 64KB 处触发硬截断并丢弃后续字节，返回带 `[TRUNCATED]` 的结果。

## Migration Plan

1. 在 `src/docker-compose/sandbox/` 下编写 Dockerfile 规范文件。
2. 在 `src/backend/app/services/sandbox/` 下实现多语言驱动、管理服务与 Schemas。
3. 编写 `tests/test_sandbox.py` 验证环境裁剪、参数约束、多语言执行及截断逻辑。
4. 编写专门设计文档 `10-Agent多语言瞬态计算沙箱架构设计.md` 并精准融入 Part 体系文档。
