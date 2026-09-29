# Design

## Context

hzrukazeCockpit 核心数据持久化层已建立 `DeviceAsset`（记录资产 IP、端口、平台类型、认证类型与 OpenBao 凭据路径引用）与 `CommandAuditLog`（记录命令流水与日志落盘路径）。项目预留了 `data/logs/` 存证空间，环境已安装异步驱动 `asyncssh 2.24.0`。详见 `proposal.md`。

## Goals / Non-Goals

**Goals:**
- 构建统一的异步设备适配抽象接口 `BaseDeviceAdapter` 与不可变执行结果规范 `ExecutionResult`。
- 实现 Linux 异步适配器（`LinuxSSHAdapter`）：
  - 支持标准非交互 Exec 模式与交互 PTY 会话；
  - 内置高性能 ANSI 转义字符清洗引擎；
  - 实现 **Python JSON-stdio Pipeline** 内存管道：通过 SSH stdin 注入微型 Python 脚本，直接回传强类型 JSON 字典，零目标磁盘占用。
- 实现网络设备 SSH AAA 交互适配器（`NetworkSSHAdapter`）：
  - 支持 AAA 集中账号密码登录；
  - 实现 **Enable/Super 自动提权状态机**（匹配密码提示符并灌入提权密钥）；
  - 实现**自动消除分页**机制（`terminal length 0` / `screen-length 0 temporary`）；
  - 动态识别特权提示符（`#`, `]`）作为命令执行结束判定，带超时熔断保护。
- 建立会话字节流落盘与 TACACS+ 审计关联机制（`data/logs/{device_id}/{run_id}.log`）。
- 实现统一适配网关（`DeviceAdapterGateway`），根据资产元数据自动调度适配驱动。

**Non-Goals:**
- 不在此变更中搭建或替代企业 TACACS+ 认证服务端（平台作为 AAA 客户端接入并对齐审计流水）。
- 不在此变更中实现前端 Web 终端交互组件（由后续 Web HUD 承接）。

## Decisions

### 1. 统一接口与标准化数据契约
- **决定**：定义 `BaseDeviceAdapter`（`connect()`, `execute_command(cmd, timeout)`, `disconnect()`, `check_alive()`），返回标准化 `ExecutionResult`。
- **理由**：无论底层是 Linux 还是各品牌网络设备，上层 Agent 与工作流只需调用统一契约，无需关心底层是 Exec 管道还是 PTY 提示符状态机。

### 2. Linux 结构化最优解：Python JSON-stdio Pipeline
- **决定**：除标准 Shell 文本下发外，针对指标和系统事实采集，优先采用 `python3 -` 管道模式，将轻量 Python 脚本经 stdin 直接灌入目标机内存，从 stdout 读取标准 JSON。
- **理由**：Linux 发行版（Ubuntu, Debian, RHEL, CentOS, openEuler）几乎 100% 预装 Python 3；直接返回结构化字典彻底杜绝了 Shell `grep/awk/cut` 对语言环境（中英文）、空格排版的脆弱依赖，且目标机完全不写磁盘。
- **替代方案**：要求安装私有 Agent 或仅执行 Shell 命令。前者违反免客户端原则，后者解析极其脆弱易错。

### 3. 网络设备万能保底通道：SSH AAA + Enable/Super 状态机
- **决定**：网络设备适配器基于 PTY 会话构建提示符驱动状态机。连接建立后依次执行：
  1. 识别普通提示符（`>` 或 `<`）；
  2. 下发提权指令（Cisco `enable` / 华为 `super`）并自动补全提权密码，验证进入特权提示符（`#` 或 `]`）；
  3. 下发消分页指令（`terminal length 0` / `screen-length 0 temporary`）；
  4. 进入单条指令下发与特权提示符收尾等待态。
- **理由**：现网大量接入层交换机与老旧设备未开启或不支持 NETCONF/RESTCONF，SSH AAA 是覆盖率最高的生产兜底通道。

### 4. 消除分页自动化（Paging Suppression）
- **决定**：会话握手后首条隐式指令强制消除分页。
- **理由**：网络设备执行 `display current-configuration` 或 `show run` 时若未消分页，会因 `--More--` 停顿导致会话永久卡死超时。

### 5. 原始会话存证与 TACACS+ 审计闭环
- **决定**：所有流入与流出的原始字节流无损写入 `data/logs/{device_id}/{run_id}.log`。
- **理由**：结合企业 TACACS+ 的 Accounting（计费/审计）报文，形成客户端本地存证与设备端 AAA 记录的双重不可抵赖核验。

## Risks / Trade-offs

- **[风险] 网络设备交互中出现未预料的提示符（如 `Are you sure? [Y/N]`）导致连接卡死**  
  → **缓解方案**：单次命令回显等待施加 `read_timeout`（默认 30 秒），超时未见闭合特权提示符即中断并标记为超时，避免阻塞异步事件循环。
- **[风险] 极简 Linux 容器/嵌入式镜像未安装 Python 3 导致 JSON 管道失败**  
  → **缓解方案**：在初始化探测 `python3` 可用性，若不存在则平滑降级为原生 Shell Exec 文本模式。
