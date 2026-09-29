# Proposal

## Why

hzrukazeCockpit 本地数据模型与持久化底座（`DeviceAsset`、`SecurityRule`、`CommandAuditLog`）已就绪。为了让上层的业务 API、多 Agent 与 Temporal 长任务能够安全受控地下发命令并获取设备事实，平台亟需建立免客户端（Agentless）、多协议原生集成的设备适配层。本方案秉持“借力已有生态、让设备极简/零配置、优选最佳传输信道、强化 TACACS+ 审计联动”的原则，既为经典网络设备提供 SSH AAA 兜底与 Enable/Super 特权提权，又为 Linux 服务器提供免文本清洗的 Python JSON-stdio 管道最优解，并实现原始会话日志落盘。

## What Changes

- **统一适配基类与契约定义**：在 `app/adapters/base.py` 中定义抽象基类 `BaseDeviceAdapter`、标准执行结果模型 `ExecutionResult` 与异常层次结构。
- **Linux 异步适配驱动（双信道）**：
  - 在 `app/adapters/linux.py` 实现基于 `asyncssh` 的原生 OpenSSH Exec 通道与 PTY 交互会话，内置高性能 ANSI 转义字符清洗引擎；
  - 实现 **Python JSON-stdio Pipeline 内存管道**最优解：通过 SSH stdin 直接将轻量 Python 脚本灌入目标机原生 Python 3 执行，零磁盘写入并直接返回纯净 JSON 对象。
- **网络设备 SSH AAA 交互适配驱动（万能保底）**：
  - 在 `app/adapters/network.py` 实现网络通用 PTY 交互状态机，适配多厂商方言（Cisco、Huawei、H3C 等）；
  - 支持 AAA 集中账号密码登录；
  - 实现 **Enable / Super 特权模式自动提权**（匹配密码提示符并注入提权密钥）；
  - 实现**自动消除分页**机制（`terminal length 0` / `screen-length 0 temporary`），彻底杜绝 `--More--` 挂起卡死；
  - 动态识别设备特权提示符（`#`, `]`）作为命令执行结束判定。
- **TACACS+ 审计日志联动契约**：
  - 适配器在建立连接时透传会话与任务关联标识（`trace_id`），支持与企业自建 TACACS+ 守护进程生成的逐条命令 Accounting（计费/审计）记录进行双向交叉核验。
- **统一设备适配网关与存证落盘**：
  - 在 `app/adapters/gateway.py` 实现协议分发调度（`DeviceAdapterGateway`）；
  - 负责将完整原始带转义的会话交互字节流统一落盘至 `data/logs/{device_id}/{run_id}.log`，供回放核验与审计调查。
- **自动化测试**：
  - 在 `tests/` 中编写针对适配器状态机、ANSI 清洗、JSON 管道与结果模型的单元测试。

## Capabilities

### New Capabilities
- `device-adapters-and-protocols`: 定义 Linux 服务器与网络设备免客户端多协议适配能力（包括原生 OpenSSH、Python JSON-stdio 管道、网络设备 SSH AAA 状态机与 Enable/Super 提权、消分页机制、TACACS+ 审计支持及原始交互日志落盘）。

### Modified Capabilities
<!-- 无需修改现有主规范的既有需求 -->

## Impact

- **代码模块**：主要涉及 `src/backend/app/adapters/`（新增 `base.py`, `linux.py`, `network.py`, `gateway.py`）及统一导出 `app/adapters/__init__.py`。
- **日志持久化**：使用项目已预留的 `data/logs/` 目录进行会话字节流存证。
- **依赖**：复用既有的 `asyncssh>=2.14.0`，无需额外增补重量级外部第三方库。
