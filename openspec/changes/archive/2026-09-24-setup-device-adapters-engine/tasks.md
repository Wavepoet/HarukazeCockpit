# Tasks

## 1. 适配层抽象规范与数据模型 (Adapter Contracts & Execution Result)

- [x] 1.1 编写 `src/backend/app/adapters/base.py`，定义 `BaseDeviceAdapter` 抽象基类、`ExecutionResult` 不可变数据模型与适配器异常层次结构，验证模块导入与继承正常
- [x] 1.2 编写 `src/backend/app/adapters/ansi.py`，实现微秒级 ANSI 转义控制序列清洗器与换行归一化函数，验证色彩代码与光标移动符彻底剔除

## 2. Linux 异步适配器与 Python 内存管道 (Linux Adapter & Python Pipeline)

- [x] 2.1 编写 `src/backend/app/adapters/linux.py` 实现 `LinuxSSHAdapter`，支持基于 `asyncssh` 的非交互 Exec 模式与交互 PTY 会话，验证命令执行与精确退出码提取
- [x] 2.2 在 `LinuxSSHAdapter` 中实现 `run_python_pipeline` 方法，通过 SSH stdin 流式注入 Python 代码并在目标机执行，直接捕获反序列化为 JSON 结构化字典，验证零目标磁盘占用

## 3. 网络设备 SSH AAA 适配器与提权状态机 (Network SSH AAA & Privilege Escalation)

- [x] 3.1 编写 `src/backend/app/adapters/network.py` 实现 `NetworkSSHAdapter`，内置多厂商方言（Cisco、Huawei、H3C 等）消除分页指令（`terminal length 0` / `screen-length 0 temporary`）与特权提示符正则，验证会话初始化消分页逻辑
- [x] 3.2 在 `NetworkSSHAdapter` 中实现 Enable/Super 自动提权状态机与单指令交互监听器，匹配普通提示符自动提权、注入密码并检测特权符，验证超时熔断防卡死保护

## 4. 统一分发网关、审计日志落盘与测试 (Gateway, Log Storage & Tests)

- [x] 4.1 编写 `src/backend/app/adapters/gateway.py` 实现 `DeviceAdapterGateway`，根据设备平台与协议动态路由至对应适配器，并将原始会话字节流流式持久化至 `data/logs/{device_id}/{run_id}.log`，并在 `src/backend/app/adapters/__init__.py` 统一暴露导出，验证接口调用与日志文件生成
- [x] 4.2 在 `tests/` 目录下编写 `test_adapters.py` 自动化测试用例，覆盖适配器抽象、ANSI 清洗、Linux 模拟会话、网络提权状态机及网关路由，运行 `uv run pytest`，验证测试全量通过
- [x] 4.3 依据“多协议最优选型、网络 SSH AAA 坚实兜底、TACACS+ 审计支持与 Linux 结构化管道”原则，更新 `docs/markdown/服务架构与本地部署/01-自研边界与服务分工.md` 中受管设备接入原则相关内容，验证仅修改相关内容且文档表述一致准确
