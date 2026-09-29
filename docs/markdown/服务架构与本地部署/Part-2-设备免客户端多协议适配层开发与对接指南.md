# Part 2: 设备免客户端多协议适配层开发与对接指南

> **编写日期**：2026-09-26  
> **所属分部**：Part 2（设备免客户端多协议适配与命令执行引擎）  
> **文档定位**：系统性记录 Part 2 设备免客户端（Agentless）适配底座的架构设计、协议状态机实现与调度网关机制，并为后续模块（Part 3 规则引擎、Part 4 Temporal 工作流、Part 5 业务 API、Part 6 Web 驾驶舱）提供标准化的执行调度与日志消费契约。

---

## 1. 架构定位：零侵入免客户端 (Agentless Multi-Protocol Engine)

在企业级混合基础设施（Linux 服务器集群 + 各厂商路由器/交换机/防火墙）中，为每台被管设备安装专有 Agent 往往面临安全审批严苛、内核兼容性差、跨平台维护成本极高的问题。

Part 2 的核心使命是**“彻底免除客户端侵入，仅依赖目标设备原生开放的标准协议（SSH/PTY）实施高稳定性、可审计的交互与命令执行”**：

```text
+---------------------------------------------------------------------------------------+
|                       调用方 (Temporal Activity / REST API / 测试演练)                 |
+-------------------------------------------+-------------------------------------------+
                                            |
                                            | 1. 调用 gateway.execute_command(...)
                                            v
+=======================================================================================+
|                   统一调度网关 (DeviceAdapterGateway, src/.../adapters/gateway.py)    |
|                                                                                       |
|   - 规则前置拦截: 联动 Part 3 RuleEngine (阻断 / 审批中断 / 放行)                    |
|   - 凭据动态绑定: 整合 OpenBao 密钥库 (用户名/密码/私钥/Enable Secret)                |
|   - 路径防穿越清洗: data/logs/{clean_device_id}/{clean_run_id}.log                    |
|   - 协议与品类路由分发 (Platform Dispatcher)                                         |
+=======================================================================================+
                   |                                                 |
                   v (category: server)                              v (category: network)
+---------------------------------------+         +---------------------------------------+
|   LinuxSSHAdapter (原生 OpenSSH 引擎)  |         |  NetworkSSHAdapter (网络会话状态机)   |
|   - 长连接复用与异步 non-blocking     |         |  - 多厂商方言 (Cisco/Huawei/H3C/...)  |
|   - 流式多路复用落盘 (PTY Tee 流)     |         |  - 自动消分页 (terminal length 0)     |
|   - 零磁盘 Python JSON 内存管道       |         |  - AAA Enable/Super 特权提权状态机    |
+---------------------------------------+         +---------------------------------------+
                   |                                                 |
                   +------------------------+------------------------+
                                            |
                                            v 2. 返回只读规范结果载体
+---------------------------------------------------------------------------------------+
|  ExecutionResult (不可变实体: frozen=True)                                             |
|    - status: SUCCESS / FAILED / TIMEOUT                                               |
|    - stdout / stderr: 经 ANSI 清洗后的纯净文本                                        |
|    - raw_log_path: 完整原始字节日志落盘绝对路径                                       |
|    - structured_data: Python 管道返回的结构化字典                                     |
|    - extra["matched_rule_id"]: 关联安全规则标识                                       |
+---------------------------------------------------------------------------------------+
```

---

## 2. 这个部分怎么做 (Implementation Blueprint)

### 2.1 不可变结果载体与异常继承树

- **源码位置**：[`src/backend/app/adapters/base.py`](file:///home/qyc/Dev/AI/hzrukazeCockpit/src/backend/app/adapters/base.py)
- **技术要点**：
  1. **不可变实体保证 (`frozen=True`)**：返回的 `ExecutionResult` 为 Pydantic V2 冻结实体，任何外部模块无法在内存中篡改命令的退出码、输出或审计路径，确保不可篡改性；
  2. **异步上下文协议 (`__aenter__` / `__aexit__`)**：规范所有适配器必须实现异步上下文管理器，确保连接建立、命令下发与底层网络套接字（Socket）的安全关闭与资源回收；
  3. **细分异常体系**：继承自 `DeviceAdapterError`，明确区分连接失败（`DeviceConnectionError`）、鉴权失败（`DeviceAuthError`）、超时（`DeviceTimeoutError`）及命令异常（`DeviceCommandError`），便于上层 Temporal 重试策略进行针对性处理。

### 2.2 终端回显与 ANSI 控制序列清洗引擎

- **源码位置**：[`src/backend/app/adapters/ansi.py`](file:///home/qyc/Dev/AI/hzrukazeCockpit/src/backend/app/adapters/ansi.py)
- **技术要点**：
  - 针对 PTY 会话中伴随的 ANSI 彩色转义字符（如 `\x1b[31m`）、CSI 光标移动序列、回车符（`\r\n` -> `\n`）实施高性能正则过滤；
  - 剥离命令本身的回显（Echo Strip），确保入库入表的 `stdout` 与前端 Web 呈现纯净的执行结果，同时将未清洗的原始字节完整写入 `data/logs/`。

### 2.3 原生 Linux 服务器适配器 (`LinuxSSHAdapter`)

- **源码位置**：[`src/backend/app/adapters/linux.py`](file:///home/qyc/Dev/AI/hzrukazeCockpit/src/backend/app/adapters/linux.py)
- **核心实现**：
  1. **异步 OpenSSH 长连接复用**：基于 `asyncssh` 构建连接池，支持密码认证、RSA/ED25519 私钥认证及 `known_hosts` 校验；
  2. **实时流式双写（Tee 流落盘）**：
     - 在命令执行期间，通过异步读取 stdout/stderr 数据流，不仅在内存中累计缓冲，还通过异步多路复用**毫秒级追加落盘**至 `data/logs/{device_id}/{run_id}.log`；
     - Web 前端可通过长轮询或 SSE 实时读取该日志文件，查看当前命令正在输出的进度；
  3. **Agentless Python 零磁盘内存管道 (`run_python_pipeline`)**：
     - **痛点**：对于深度的系统巡检或复杂逻辑，单纯下发 Bash 字符串难以处理转义且无法获取结构化数据；传统的做法是往目标机器 SFTP 传一个 `.py` 脚本执行后删除，但在只读文件系统或严格审计场景下容易被阻断。
     - **解决方案**：将 Python 脚本在本地 Base64 编码，通过 `python3 -` 从标准输入（stdin）流式喂入远程宿主机的 Python 解释器内存中执行；远程脚本将采集到的数据以 JSON 格式打印到 stdout；适配器自动解析为 Python `dict` 并封装入 `ExecutionResult.structured_data`，**全过程远程磁盘 0 写入**！

### 2.4 网络设备适配器与特权状态机 (`NetworkSSHAdapter`)

- **源码位置**：[`src/backend/app/adapters/network.py`](file:///home/qyc/Dev/AI/hzrukazeCockpit/src/backend/app/adapters/network.py)
- **核心实现**：
  1. **厂商方言自动匹配**：
     - 覆盖 Cisco IOS/NX-OS、Huawei VRP、H3C Comware、Arista EOS、Juniper Junos 等主流网络操作系统；
  2. **自动消分页机制**：
     - 网络设备默认会在长输出（如 `show running-config`）时弹出 `--More--` 停顿等待空格键；
     - 适配器在握手成功后立即自动下发厂商特定的消分页指令（如 Cisco 的 `terminal length 0`、华为的 `screen-length 0 temporary`），彻底消除执行阻塞；
  3. **特权模式自动化提权状态机 (AAA Enable/Super)**：
     - 设备登录后常处于普通用户态（提示符形如 `Router>` 或 `<Huawei>`）；
     - 状态机自动检测提示符末尾字符：若检测到处于低权限态，自动发送 `enable` 或 `super` 命令；
     - 捕获紧随其后的 `Password:` 提示，安全填入 OpenBao 托管的特权密码；
     - 直至确认提示符转为特权态（如 `Router#` 或 `[Huawei]`）后，才开始执行用户的业务指令。

### 2.5 统一调度网关与防路径穿越加固 (`DeviceAdapterGateway`)

- **源码位置**：[`src/backend/app/adapters/gateway.py`](file:///home/qyc/Dev/AI/hzrukazeCockpit/src/backend/app/adapters/gateway.py)
- **核心实现**：
  1. **智能分发**：根据设备实体的 `category`（`server` vs `network`）与 `platform` 字符串，自动实例化 `LinuxSSHAdapter` 或 `NetworkSSHAdapter`；
  2. **防路径穿越安全沙箱**：
     - 审计日志文件路径由 `resolve_log_path(device_id, run_id)` 生成；
     - 对输入的 `device_id` 与 `run_id` 施加严格的字符白名单清洗（`re.sub(r"[^\w\.-]", "_", str(x))`），**彻底封死以 `../../etc/passwd` 等相对路径恶意破坏文件系统的漏洞路径**；
  3. **规则引擎无缝级联**：
     - 在实际建连前调用 `rule_engine.evaluate_command(cmd, device)`；
     - 遇到 `BLOCK` 抛出 `SecurityBlockError`，遇到 `REQUIRE_APPROVAL` 抛出 `ApprovalRequiredError`；
     - 任何安全事件均通过 `anyio.to_thread.run_sync` 异步写入日志文件，不占用主事件循环。

---

## 3. 怎么和这个部分对接 (Integration & Consumption Contracts)

### 3.1 与 Part 4 Temporal Activity 对接规范

在 Part 4 的命令执行 Activity 中，网关作为核心执行构件：

```python
from app.adapters.gateway import DeviceAdapterGateway
from app.adapters.base import ExecutionResult, DeviceConnectionError, DeviceTimeoutError
from app.rules.models import SecurityBlockError, ApprovalRequiredError
from temporalio import activity
from temporalio.exceptions import ApplicationError

@activity.defn
async def execute_remote_command_activity(params: dict) -> dict:
    """Temporal Activity：执行单条设备命令。"""
    gateway = DeviceAdapterGateway(rule_engine=activity.injected_rule_engine)
    
    try:
        result: ExecutionResult = await gateway.execute_command(
            device=params["device"],
            cmd=params["command"],
            credentials=params["credentials"], # 来自 OpenBao
            run_id=activity.info().workflow_id,
            timeout=params.get("timeout", 60.0),
        )
        return {
            "status": result.status.value,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "exit_code": result.exit_code,
            "duration_ms": result.duration_ms,
            "raw_log_path": result.raw_log_path,
            "matched_rule_id": result.extra.get("matched_rule_id"),
        }
    except SecurityBlockError as e:
        # 硬阻断：属于确定性安全违规，标记 non_retryable 拒绝无意义重试
        raise ApplicationError(f"Security Blocked: {e.verdict.reason}", non_retryable=True)
    except ApprovalRequiredError as e:
        # 需审批：向外透传审批工单号，供 Workflow 转入挂起休眠
        raise ApplicationError("ApprovalRequired", details=[e.ticket_id, e.verdict.reason], non_retryable=True)
    except (DeviceConnectionError, DeviceTimeoutError) as e:
        # 网络抖动：允许 Temporal 按默认指数退避算法进行重试
        raise ApplicationError(f"Network transient error: {e}", non_retryable=False)
```

### 3.2 零磁盘 Python 管道调用契约 (Linux 批量指标采集)

当 Agent 或巡检服务需要获取 Linux 系统的网卡流量、磁盘挂载点等结构化状态时：

```python
inspect_script = """
import json, os, psutil
data = {
    "cpu_percent": psutil.cpu_percent(),
    "memory_used_gb": round(psutil.virtual_memory().used / (1024**3), 2),
    "load_avg": os.getloadavg(),
}
print(json.dumps(data))
"""

result = await gateway.run_pipeline(
    device=linux_server_asset,
    python_code=inspect_script,
    credentials=credentials,
    run_id="run_inspect_001",
)

if result.status == ExecutionStatus.SUCCESS:
    metrics = result.structured_data  # 直接获得 {"cpu_percent": 12.5, ...}
```

### 3.3 与 Web 驾驶舱 HUD (Part 6) 实时日志流对接

- **文件定位**：网关生成的 `result.raw_log_path` 对应磁盘真实路径 `data/logs/{device_id}/{run_id}.log`；
- **读取消费**：Part 5 的流式日志 API（`GET /api/v1/runs/{run_id}/stream`）使用 `aiofiles` 或带有 `file.seek()` 轮询的方式读取该文件，并通过 SSE / WebSocket 实时推送到前端的 Web 纯黑终端组件。

---

## 4. 关键避坑与维护指引

1. **终端消分页超时**：
   - 某些极端老旧交换机可能对 `terminal length 0` 报错，适配器内置了降级容错机制，若消分页命令失败仅记录 Warning，不中断主执行流；
2. **异步落盘不堵塞**：
   - 所有安全拦截日志写入必须通过 `anyio.to_thread.run_sync`，绝不在 `async def` 内使用同步的 `open()` 写文件；
3. **凭据安全擦除**：
   - 适配器在连接关闭断开后，内部的 `self.password` 与 `self.private_key` 引用会被显式置空，防止在长周期常驻进程中驻留内存被 dump。
