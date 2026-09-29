# Tasks

## 1. 架构设计文档编制与系统 Part 体系融合 (Architecture Docs & Part Integration)

- [x] 1.1 编写专门的架构设计文档 `docs/markdown/服务架构与本地部署/10-Agent多语言瞬态计算沙箱架构设计.md`，详述威胁模型、物理断网、只读根文件系统、分角色预装环境、多语言驱动、I/O 内存流与宿主机自保策略，并验证文档格式与技术细节完整
- [x] 1.2 将沙箱调度与代码执行契约融入 `docs/markdown/agent协作与模式切换/03-skills与MCP管理.md`，严格保持与沙箱无关的内容不变并校验文件 diff
- [x] 1.3 在 `docs/markdown/项目制作与编写过程.md` 的演进路线图与安全架构中增补多语言计算沙箱规划，严格保持已完成 Part 描述不变并校验文件 diff

## 2. 分层沙箱镜像构建规范 (Docker Sandbox Profiles)

- [x] 2.1 创建 `src/docker-compose/sandbox/Dockerfile.base`：以极简 Linux 为底座，内置非特权用户 `sandbox` (UID 10001)，保留核心文本处理工具，彻底移除所有网络与提权工具，并验证 Dockerfile 语法正确性
- [x] 2.2 创建 `src/docker-compose/sandbox/Dockerfile.network`：基于 base 预装网络配置解析与工程库（`netaddr`, `ciscoconfparse`, `textfsm` 等），并验证 Dockerfile 语法正确性
- [x] 2.3 创建 `src/docker-compose/sandbox/Dockerfile.server`：基于 base 预装系统运维与配置解析库（`jinja2`, `pyyaml`, `tomli`, `pydantic` 等），并验证 Dockerfile 语法正确性

## 3. 多语言驱动与沙箱核心服务实现 (Sandbox Engine & Drivers)

- [x] 3.1 创建 `src/backend/app/services/sandbox/schemas.py`：定义 `SandboxExecutionRequest`、`SandboxExecutionResult`、`LanguageType`、`AgentProfile` 等数据模型并验证类型校验
- [x] 3.2 创建 `src/backend/app/services/sandbox/drivers.py`：实现 Python 驱动（`-u` 无缓冲）与 Bash 驱动（`--noprofile --norc -e -o pipefail` 纯批处理非交互），并验证驱动参数组装与执行封装
- [x] 3.3 创建 `src/backend/app/services/sandbox/self_preservation.py`：实现平台自身免疫过滤器 (`SelfTargetFilter`)，动态枚举宿主机网卡、回环及 Docker 网桥 IP，验证对本机目标的硬熔断阻断
- [x] 3.4 创建 `src/backend/app/services/sandbox/manager.py`：实现 `SandboxManager`，基于 Docker Engine REST API 异步管理瞬态微容器生命周期（强制 `network_mode: none`, `read_only: true`, `tmpfs`, `cap_drop: ALL`, `pids_limit: 50`, `mem_limit: 256m`, `cpu_quota: 50000`, 15s 硬超时, 64KB 输出截断与即焚销毁）

## 4. 自动化测试与全链路验证 (Testing & Verification)

- [x] 4.1 编写 `tests/test_sandbox.py` 单元与集成测试，覆盖多语言驱动、自身免疫过滤器、容器参数校验、输出截断与超时熔断逻辑，并运行 `pytest` 确保 100% 测试通过
- [x] 4.2 运行代码风格检查与完整性校验，确认未引入冗余依赖且未对现有设备网关及规则引擎造成任何破坏性副作用
