# 10-Agent 多语言瞬态计算沙箱架构设计

> **版本**：v1.0.0  
> **编写日期**：2026-09-29  
> **定位**：定义 HarukazeCockpit 中 AI Agent 编写并执行自定义/自由脚本（Python、Bash 等）时的底层安全隔离、分角色环境预装、多语言驱动封装与跑完即焚生命周期规范。

---

## 一、 架构背景与核心威胁模型

在混合基础设施的智能运维场景下，Agent（网络 Agent 与服务器 Agent）需要对数万行设备原始日志提取模式、进行配置 Diff 分析、执行复杂的网络掩码/子网聚合运算，甚至渲染与验证配置模版。为此，平台赋予 Agent 编写并运行自定义自由脚本的能力。

然而，大模型天然存在幻觉、逻辑抽风以及潜在的**提示词注入（Prompt Injection）越狱**风险。若将这些脚本直接交由部署 Cockpit 平台的宿主机或后台进程执行，将面临以下毁灭性安全威胁：

1. **宿主机环境破坏（Host Destruction）**：
   - AI 抽风执行 `rm -rf /`、清空 `/var/log`、杀掉宿主机 Docker 守护进程或修改宿主机网络配置。
2. **目标混淆与“打自己人”（Target Ambiguity）**：
   - AI 在生成排查命令时，误将宿主机本地（`127.0.0.1`、`localhost`、宿主机物理网卡 IP、Docker 网桥 IP）视作运维对象下发破坏性指令。
3. **内网横向移动与金库刺探（SSRF & Privilege Escalation）**：
   - AI 编写 Python 脚本扫描宿主机内网端口（PostgreSQL 5432、Temporal 7233、Keycloak 8080），或者试图利用未受控连接刺探 OpenBao 8200 凭据金库。
4. **容器逃逸与内核提权（Container Escape）**：
   - 依赖挂载了宿主机 `/var/run/docker.sock` 的环境，或者利用 Linux 内核特权 Capabilities 逃逸并接管宿主机。
5. **计算资源耗尽（Resource Starvation & Fork Bomb）**：
   - AI 编写无限递归函数、超大矩阵占用数百 GB 内存，或者执行 `:(){ :|:& };:` Fork 炸弹耗尽 PID 导致整机死锁。

为了从物理层面彻底消除上述威胁，平台设计了**多语言分角色瞬态安全计算沙箱（Ephemeral Code Sandbox）**。

---

## 二、 总体沙箱物理拓扑与隔离防线

```text
+-----------------------------------------------------------------------------------+
|                        宿主机 / 部署平台设备 (HOST MACHINE)                        |
|                                                                                   |
|  +-----------------------------------------------------------------------------+  |
|  | [Temporal Worker / 后端执行器]                                              |  |
|  |                                                                             |  |
|  |  1. Agent 提出代码执行请求: (语言, 脚本内容, 待处理数据, 角色类型)          |  |
|  |                                                                             |  |
|  |  2. [宿主机自保硬熔断器 (SelfTargetFilter)]                                 |  |
|  |     - 匹配目标与脚本内容是否包含本机/Docker网桥 IP                          |  |
|  |     - 若命中 -> 立即抛出 SelfTargetViolationError，当场阻断                  |  |
|  |                                                                             |  |
|  |  3. [前置静态代码快筛 (RuleEngine Code Scan)]                                |  |
|  |     - 扫描是否包含明显越狱特征或禁用的系统级系统调用                        |  |
|  |                                                                             |  |
|  |  4. [调用 Docker Unix Domain Socket 调起瞬态容器]                           |  |
|  +-------------------------------------+---------------------------------------+  |
|                                        |                                          |
|                                        v                                          |
|  +-----------------------------------------------------------------------------+  |
|  | [瞬态隔离微容器: hzrukaze-sandbox-<profile> (跑完即焚)]                      |  |
|  |                                                                             |  |
|  |   - 网络隔离: network_mode = "none" (全断网, 无法创建任何出向连接)             |  |
|  |   - 根文件系统: read_only = true (全只读, 任何写操作被内核直接拒绝)          |  |
|  |   - 内存临时盘: tmpfs /tmp (64MB) & /workspace (128MB) (无宿主机磁盘映射)    |  |
|  |   - 身份降权: User = "sandbox" (UID 10001, 非 root 运行)                     |  |
|  |   - 特权剥离: drop ALL capabilities, no-new-privileges: true                |  |
|  |   - 资源配额: mem_limit = 256m, cpu_quota = 50000 (0.5核), pids_limit = 50  |  |
|  |   - 超时强杀: 15 秒硬超时 (超时直接发送 SIGKILL 强杀)                        |  |
|  |                                                                             |  |
|  |   --> 脚本在内存中运行，输入从 stdin 灌入，标准流捕获 stdout/stderr          |  |
|  +-------------------------------------+---------------------------------------+  |
|                                        |                                          |
|                                        v                                          |
|  +-----------------------------------------------------------------------------+  |
|  | 5. [结果回收与容器即焚]                                                     |  |
|  |   - 容器进程结束，自动销毁删除 (AutoRemove: true)                            |  |
|  |   - 输出截断: 缓冲区超过 64KB 自动截断并标记 [TRUNCATED]                     |  |
|  |   - 存证归档: 记录执行审计日志 (AuditLog: 耗时、内存消耗、代码 Hash、结果)   |  |
|  |   - 安全结果回传给 Agent                                                     |  |
|  +-----------------------------------------------------------------------------+  |
+-----------------------------------------------------------------------------------+
```

---

## 三、 分角色镜像构建规范 (Profile-Based Layering)

为了在极短时间内启动容器，同时为网络 Agent 与服务器 Agent 提供专业的三方分析库，采用**多阶段分层镜像架构**：

```text
               +-------------------------------------------+
               |  src/docker-compose/sandbox/              |
               |  Dockerfile.base                          |
               |  (基础安全基底，体积 < 80MB)               |
               +---------------------+---------------------+
                                     |
                 +-------------------+-------------------+
                 |                                       |
                 v                                       v
+---------------------------------+   +---------------------------------+
| Dockerfile.network              |   | Dockerfile.server               |
| [网络 Agent 专用衍生镜像]       |   | [服务器 Agent 专用衍生镜像]     |
+---------------------------------+   +---------------------------------+
```

### 1. 基础镜像安全基底 (`Dockerfile.base`)
* **操作系统底座**：基于极简 Debian-slim 或 Alpine Linux，内置 Python 3.12 解释器与标准 Bash。
* **危险工具彻底剥离**：
  - 彻底剔除所有网络工具：`curl`, `wget`, `nc`, `ncat`, `socat`, `ssh`, `scp`, `sftp`, `telnet` 等。
  - 彻底剔除所有提权与账户管理工具：`sudo`, `su`, `useradd`, `usermod`, `chown`, `chmod` 等。
* **预置只读文本流工具**：保留纯文本分析必备二进制文件：`cat`, `grep`, `awk`, `sed`, `cut`, `sort`, `uniq`, `head`, `tail`, `wc`, `diff`。
* **无特权系统账户**：预设独立 UID/GID 为 10001 的 `sandbox` 非特权账户，且禁止登录 Shell。

### 2. 网络 Agent 专用衍生镜像 (`Dockerfile.network`)
* **继承自**：`hzrukaze-sandbox-base:latest`
* **预装专业网络分析与解析生态**：
  - `netaddr`, `ipaddress`：IP 地址计算、子网掩码推导、超网聚合。
  - `ciscoconfparse`：Cisco / Huawei 等配置文本的树形结构分析与层级块检索。
  - `textfsm`：基于模板的原始 CLI 回显结构化解析。
  - `scapy`（受限版）：离线 pcap 数据包解析与协议头解码（因无网络权限，严禁发包）。

### 3. 服务器 Agent 专用衍生镜像 (`Dockerfile.server`)
* **继承自**：`hzrukaze-sandbox-base:latest`
* **预装专业系统运维与配置解析生态**：
  - `jinja2`：复杂配置模板渲染与语法正确性验证。
  - `pyyaml`, `tomli`, `pydantic`：Linux 服务配置文件（YAML/TOML/JSON）合规校验与结构化对比。
  - `crontab` 表达式语法分析器：校验定时任务格式。
  - `systemd-unit` 语法解析库：分析 service 单元配置依赖。

---

## 四、 多语言执行引擎驱动 (Multi-Language Driver)

沙箱服务对外暴露统一执行接口，底层由 `LanguageDriver` 封装命令参数：

| 语言 | 解释器及封装命令 | 关键安全参数与行为 |
| :--- | :--- | :--- |
| **Python 3.12** | `python3 -u /workspace/script.py` 或 `python3 -u -c "<code_string>"` | 启用 `-u`（Unbuffered）无缓冲输出流，避免标准输出阻塞延迟；禁用 Python 字节码缓存写入。 |
| **Bash** | `bash --noprofile --norc -e -o pipefail /workspace/script.sh` | `--noprofile --norc` 彻底忽略任何系统和用户环境变量启动脚本；`-e -o pipefail` 确保管道中间步骤报错立即终止执行；以非交互式批处理运行。 |

---

## 五、 极端防御参数矩阵与自保机制

### 1. 容器运行时参数矩阵
每次拉起沙箱容器时，`SandboxManager` 必须强制配置以下底层隔离参数，不可被任何上层配置覆写：

```python
CONTAINER_HARDENED_CONFIG = {
    "NetworkMode": "none",                     # 物理断网
    "ReadonlyRootfs": True,                    # 根文件系统只读
    "Tmpfs": {
        "/tmp": "size=64m,noexec,nosuid",       # 内存临时盘 64MB
        "/workspace": "size=128m,nosuid"       # 内存工作盘 128MB
    },
    "CapDrop": ["ALL"],                        # 剥离所有 Linux 特权
    "SecurityOpt": ["no-new-privileges:true"], # 禁止提权
    "User": "10001:10001",                     # 非 root 账户
    "PidsLimit": 50,                           # 限制最大进程数 (防 Fork 炸弹)
    "Memory": 256 * 1024 * 1024,               # 限制最大内存 256MB
    "CpuQuota": 50000,                         # 限制最大 CPU 占用 0.5 核
    "AutoRemove": True                         # 退出后自动销毁容器
}
```

### 2. 平台自身免疫硬熔断器（Self-Target Invariant）
在调用底层启动沙箱之前，`SelfTargetFilter` 自动检测并阻断针对宿主机的任何攻击尝试：
1. **启动自检**：服务启动时动态获取宿主机回环地址（`127.0.0.1`, `::1`）、物理网卡 IP 及 Docker 网桥网关 IP（如 `172.17.0.1`）。
2. **强制校验**：一旦 Agent 提交的执行入参或待分析文本中携带上述任一 IP 作为操作或连接目标，立即抛出 `SelfTargetViolationError` 异常，中断执行流程并记录高危审计报警。

---

## 六、 内存安全 I/O 管道与输出保护

1. **输入注入**：
   - 脚本代码与输入 Payload 全部通过 Docker Exec STDIN 流式注入容器，或者直接写入 `/workspace/` tmpfs 内存卷中。
   - **严禁向容器挂载宿主机任何持久化目录（零 Bind Mounts）**。
2. **输出回收与截断**：
   - 限制容器 STDOUT/STDERR 读取缓冲区最大为 64KB。
   - 若脚本输出超过 64KB，收集器自动切断流，保留前 64KB 内容，并在尾部追加 `[TRUNCATED: OUTPUT_EXCEEDED_64KB]` 提示符，防止大模型疯狂打印消耗后端服务内存。
3. **超时熔断**：
   - 设定硬性超时阈值（默认 15 秒，最大不超过 60 秒）。
   - 若超时，`SandboxManager` 直接通过 Docker Engine 发送 `SIGKILL` 强杀容器进程，返回 `TIMEOUT` 退出状态。

---

## 七、 与系统其他模块的协同契约

1. **与 Temporal 工作流集成**：
   - 将沙箱代码执行作为标准的 Temporal Activity：`ExecuteSandboxScriptActivity`。支持按需重试、心跳上报以及精确的超时补偿。
2. **与两道硬性安全防线集成 (RuleEngine)**：
   - 脚本在进入沙箱容器前，先经由 `RuleEngine.evaluate_code()` 进行敏感字符串初筛（如静态识别 `/etc/shadow` 或反弹 Shell 关键字），命中即阻断，减少不必要的容器拉起开销。
3. **与审计与实时广播集成 (AuditLog & SSE)**：
   - 每次沙箱执行生成类型为 `AGENT_SANDBOX_RUN` 的审计日志，包含执行耗时、语言类型、退出码、代码指纹以及截断后的输出摘要，并通过 SSE 流式推送到 Web 驾驶舱 HUD。
