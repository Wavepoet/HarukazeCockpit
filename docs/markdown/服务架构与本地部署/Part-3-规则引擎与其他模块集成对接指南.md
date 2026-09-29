# Part 3: 安全防线与轻量规则引擎开发与对接指南

> **编写日期**：2026-09-25（更新于 2026-09-29 增补计算沙箱对接契约）  
> **所属分部**：Part 3（两道硬性安全防线与轻量规则引擎）  
> **文档定位**：系统性记录 Part 3 确定性安全规则引擎与 AI 堡垒机的内部实现细节（内存正则池、Web 优先双模同步、宽松/严格模式、沙箱演练），并为后续模块（Part 4 Temporal 工作流、Part 5 业务 API、Part 6 Web 驾驶舱 HUD）提供明确、可落地且具强类型约束的集成对接契约规范。

---

## 1. 架构定位：AI 专属运维堡垒机 (AI Bastion Host)

在 hzrukazeCockpit 架构中，外部大模型（LLM）具有推理与工具调用能力，但存在生成幻觉、参数越界或不可预测性风险。系统**严禁**将安全约束寄托于模型的 Prompt 遵从度，必须在自研系统侧构建确定性的“硬性安全防线与 AI 堡垒机”。

Part 3 规则引擎的核心职责是：**在命令或配置真正触达受管基础设施（Linux / 网络设备）前的最后一毫秒，实施微秒级确定性安全拦截、分级审批挂起以及全链路审计绑定**。

```text
                                  +-----------------------------+
                                  |   AI Agent 推理与规划运行时 |
                                  +-----------------------------+
                                                 |
                                                 | 提议执行命令 (意图)
                                                 v
+=============================================================================================+
|                      Part 3: 安全防线与规则引擎核心控制面 (Rule Engine)                     |
|                                                                                             |
|   1. 内存分桶剪枝 (Bucketing)        2. 只读白名单速通 (<50µs)        3. 冲突决议最严格优先  |
|      (category, platform, env)          (show / display / uptime)        (BLOCK > APPROVAL) |
+=============================================================================================+
        |                                        |                                     |
        v (BLOCK: 硬拦截)                        v (REQUIRE_APPROVAL: 审批)            v (ALLOW: 放行)
+-----------------------+              +-----------------------+             +-----------------------+
| 记录阻断审计日志      |              | 挂起 Temporal 工作流  |             | 执行网关代填凭据      |
| 抛出 SecurityBlock    |              | 唤起 Web 审批卡片弹窗 |             | 建立底层 SSH 交互通道 |
+-----------------------+              +-----------------------+             +-----------------------+
```

---

## 2. 这个部分怎么做 (Implementation Blueprint)

### 2.1 不可变实体与类型安全异常体系

- **源码位置**：[`src/backend/app/rules/models.py`](file:///home/qyc/Dev/AI/hzrukazeCockpit/src/backend/app/rules/models.py)
- **核心数据模型**：
  1. `CompiledRule`：编译后的纯内存规则模型，存储预编译正则 `regex_pattern: Pattern[str]`、目标范围元数据（`category`, `platforms`, `environment`）及动作（`ALLOW`, `BLOCK`, `REQUIRE_APPROVAL`）；
  2. `RuleVerdict`：只读判定结果对象（`frozen=True`），封装裁决动作 `action`、命中规则编号 `matched_rule_id`、风险等级 `risk_level`、拦截/整改理由 `reason`，以及便捷判断属性（`is_allowed`, `is_blocked`, `requires_approval`）；
  3. `VerdictAction` 与 `RiskLevel`：强类型枚举，彻底杜绝魔法字符串。
- **业务异常继承树**：
  - `SecurityRuleError`：规则引擎基础根异常；
  - `SecurityBlockError(e.verdict)`：明确不可执行的硬阻断异常；
  - `ApprovalRequiredError(e.verdict, e.ticket_id)`：需人工介入的审批挂起异常，携带生成的唯一工单号 `ticket_id`（形如 `APPR_xxxxxxxxxxxx`）。

### 2.2 内存微秒级正则索引池 (`RuleRegistry`)

- **源码位置**：[`src/backend/app/rules/registry.py`](file:///home/qyc/Dev/AI/hzrukazeCockpit/src/backend/app/rules/registry.py)
- **高性能匹配机制**：
  1. **资产平台分桶（Bucketing）**：按 `category`（`server`/`network`）和 `platform`（`linux-all`, `network-all`, `ubuntu`, `cisco_ios` 等）进行哈希分桶，规避遍历全量无关规则；
  2. **只读白名单极速通路（Fast-Pass）**：在分桶内优先执行白名单指令匹配（如 `uptime`, `show ip interface brief`, `display current-configuration`），一旦命中在 **50 微秒** 内直接返回 `ALLOW`，跳过后续复杂黑名单正则扫描；
  3. **冲突决议最严格优先原则 (Strictness Resolution)**：当一条复杂多管道指令匹配多条规则时，按照 `BLOCK` > `REQUIRE_APPROVAL` > `ALLOW` 进行自动收敛消解，永远以最安全的策略兜底。

### 2.3 评测中枢与零停机原子热重载 (`RuleEngine`)

- **源码位置**：[`src/backend/app/rules/engine.py`](file:///home/qyc/Dev/AI/hzrukazeCockpit/src/backend/app/rules/engine.py)
- **核心实现**：
  1. **多行脚本全行扫描**：对于传入的多行复合脚本（如 Bash 或 Python 脚本），逐行拆分评测并按最严准则收敛；
  2. **默认宽松模式 + 严格模式自由切换**：
     - **默认宽松模式（Permissive Default）**：已知高危黑名单拦截、重大变更审批，其余日常运维操作默认直接放行（`ALLOW`）；
     - **严格审查模式（Strict Mode）**：可在全局配置中一键开启，未在显式白名单中的未知指令全部转入 `REQUIRE_APPROVAL`；
  3. **内存指针原子替换（Atomic Hot-Swap）**：
     - 调用 `engine.set_registry(new_registry)` 仅需单次指针赋值操作，无需加锁重启服务，在数百并发任务下实现**零停机平滑更新生效**。

### 2.4 YAML 存储与 Web 优先双模同步服务 (`RuleSyncService`)

- **源码位置**：[`src/backend/app/rules/yaml_store.py`](file:///home/qyc/Dev/AI/hzrukazeCockpit/src/backend/app/rules/yaml_store.py) 及 [`src/backend/app/rules/sync.py`](file:///home/qyc/Dev/AI/hzrukazeCockpit/src/backend/app/rules/sync.py)
- **同步哲学与机制**：
  1. **Web 运行时权威（Live Authority）**：以 PostgreSQL `security_rules` 表为准，Web 控制台的一切调整具备最高优先级；
  2. **冷启动“仅插入、不覆盖”原则**：后端服务启动时扫描 `rules/command/*.yaml` 与 `rules/code/*.yaml`，仅当数据库不存在该 `rule_id` 时才执行插入，坚决不踩踏 Web 端已修改的自定义规则；
  3. **GitOps 反向导出能力**：提供 `RuleSyncService.export_db_to_yaml_files()`，支持将 Web 端沉淀的最佳实践反向导出为 YAML 文件，提交 Git 进行团队代码评审与持久备份。

### 2.5 预置宽松基线规则集

- **Linux 服务器规则**：[`rules/command/server_linux.yaml`](file:///home/qyc/Dev/AI/hzrukazeCockpit/rules/command/server_linux.yaml)
  - 硬拦截：`rm -rf /`、`mkfs.*`、裸盘写入 `dd of=/dev/sd*`、清空防火墙 `iptables -F`；
  - 需审批：`reboot`、`shutdown`、`poweroff`、修改特权配置 `chmod 777`；
  - 白名单速通：`cat /proc/*`、`uptime`、`ps aux`、`df -h`、`free -m`。
- **网络设备规则**：[`rules/command/network_devices.yaml`](file:///home/qyc/Dev/AI/hzrukazeCockpit/rules/command/network_devices.yaml)
  - 硬拦截：抹除启动配置 `write erase` / `erase startup-config`、格式化存储 `format flash:`；
  - 需审批：重启设备 `reload` / `reboot`、关闭核心物理端口 `shutdown`；
  - 白名单速通：`show *`、`display *` 系列只读查看指令。

### 2.6 零副作用离线沙箱演练基准 (`DryRunService`)

- **源码位置**：[`src/backend/app/rules/dry_run.py`](file:///home/qyc/Dev/AI/hzrukazeCockpit/src/backend/app/rules/dry_run.py)
- **核心价值**：
  - 提供 `simulate_command()` 纯离线推演接口，输入命令字符串与目标资产属性，输出包含判定结果、命中规则、正则匹配段以及**微秒级执行延迟统计（`duration_us`）**；
  - 允许传入草案规则（Draft Rules），供管理员在保存上线前评估规则效果。

---

## 3. 怎么和这个部分对接 (Integration & Consumption Contracts)

### 3.1 与设备适配执行网关 (DeviceAdapterGateway) 对接规范

网关在获取 OpenBao 密钥与打开 SSH 通道前执行前置裁决：

```python
from app.rules.engine import RuleEngine
from app.adapters.gateway import DeviceAdapterGateway

# 网关初始化注入全局规则引擎单例
gateway = DeviceAdapterGateway(rule_engine=active_rule_engine)

# 执行命令下发
result = await gateway.execute_command(
    device=device_asset,
    cmd="reboot",
    credentials=credentials,
    run_id="run_1024_abc",
)
```

#### 异常映射与状态转移
| 裁决动作 | 网关行为与抛出异常 | 异常属性与字段 | 下游影响 |
| :--- | :--- | :--- | :--- |
| **`BLOCK`** | 抛出 `SecurityBlockError` | `e.verdict`: 裁决实体<br>`e.verdict.matched_rule_id`<br>`e.verdict.reason` | 立即阻断；追加 `[SECURITY INTERCEPT - BLOCK]` 原始日志；不建立底层网络连接。 |
| **`REQUIRE_APPROVAL`**| 抛出 `ApprovalRequiredError` | `e.verdict`: 裁决实体<br>`e.ticket_id`: 审批工单编号<br>`e.verdict.reason` | 立即中断；追加工单流水；向外抛出工单号供 Temporal 工作流进入休眠。 |
| **`ALLOW`** | 正常执行返回 `ExecutionResult` | `result.extra["matched_rule_id"]` | 正常下发执行；审计记录关联规则 ID。 |

### 3.2 与 Temporal 工作流引擎 (Part 4) 对接规范

在 Part 4 的 Activity 中捕获规则引擎异常并转化为 Temporal 状态：

```python
from app.rules.models import ApprovalRequiredError, SecurityBlockError
from temporalio import activity
from temporalio.exceptions import ApplicationError

@activity.defn
async def execute_device_command_activity(params: CommandParams) -> CommandResult:
    try:
        res = await gateway.execute_command(
            device=params.device,
            cmd=params.command,
            run_id=params.run_id,
        )
        return CommandResult.from_execution(res)
    except SecurityBlockError as e:
        # 阻断异常不可重试 (non_retryable=True)
        raise ApplicationError(f"Security Blocked: {e.verdict.reason}", non_retryable=True)
    except ApprovalRequiredError as e:
        # 透传工单号，驱动工作流转入 wait_condition 等待审批 Signal
        raise ApplicationError("ApprovalRequired", details=[e.ticket_id, e.verdict.reason], non_retryable=True)
```

### 3.3 与统一业务 RESTful API 与沙箱 (Part 5) 对接规范

1. **规则热更新路由契约**：
   - 任何 `POST /api/v1/rules` 或 `PUT /api/v1/rules/{id}` 操作，在提交数据库事务后，必须调用：
     ```python
     await RuleSyncService.refresh_engine_from_db(session, active_rule_engine)
     ```
2. **沙箱演练端点 (`POST /api/v1/rules/dry-run`)**：
   - 请求体传入拟测试命令与设备分类，直接调用 `DryRunService.simulate_command()`，返回包括 `duration_us` 在内的详尽推演轨迹。

### 3.4 与 Web 驾驶舱前端 HUD (Part 6) 对接规范

1. **规则管理列表**：展示 `rule_id`、`action` 徽章、`risk_level`（映射阶梯核心红 `#bc0000`）及行内开关；
2. **审批交互弹窗 (Approval Modal HUD)**：捕获到 `REQUIRE_APPROVAL` 信号后弹出提示，显示工单编号与整改指引，管理员点击【批准】发送 Signal 继续执行。

### 3.5 与 Agent 多语言瞬态计算沙箱对接规范

为防止 AI Agent 编写的自定义分析脚本（Python 3.12 / Bash）在进入沙箱容器前包含明显恶意注入或系统级攻击指令，规则引擎为计算沙箱提供前置轻量级静态初筛防线：

1. **前置静态代码快筛 (Pre-Execution Static Scan)**：
   - 在拉起微容器之前，沙箱管理器前置调用 `RuleEngine.evaluate_code()` 对脚本代码按行拆解进行正则敏感度判定（如匹配敏感路径 `/etc/shadow`、提权工具探测、反弹 Shell 关键字特征等）；
   - 一旦命中 `BLOCK`，在**零容器拉起开销**的前提下直接抛出 `SecurityBlockError` 中断执行，防止无效的 Docker 容器生命周期抖动；
2. **双重防线协同调用契约**：
   ```python
   from app.rules.engine import RuleEngine
   from app.rules.models import SecurityBlockError
   from app.services.sandbox.schemas import SandboxExecutionRequest
   from app.services.sandbox.self_preservation import SelfTargetFilter

   async def pre_execution_guard(
       request: SandboxExecutionRequest,
       rule_engine: RuleEngine,
       self_filter: SelfTargetFilter,
   ) -> None:
       # 防线 1: 平台自身免疫硬熔断 (拒绝指向本机与 Docker 网桥的一切目标)
       self_filter.validate_request(request)

       # 防线 2: 规则引擎静态代码多行快筛 (按最严准则收敛)
       verdict = await rule_engine.evaluate_code(
           code=request.code,
           language=request.language,
           role_profile=request.profile,
       )
       if verdict.is_blocked:
           raise SecurityBlockError(verdict)
   ```
3. **架构参考跳转**：
   - 详细沙箱物理断网、只读根盘、分角色预装镜像与跑完即焚生命周期规范详见专门文档 [`10-Agent多语言瞬态计算沙箱架构设计.md`](10-Agent多语言瞬态计算沙箱架构设计.md)。

---

## 4. 关键避坑与维护规范

1. **白名单正则表达式性能**：
   - 白名单规则必须使用锚定符（如 `^` 和 `\s*`），避免宽泛模糊匹配导致绕过风险；
2. **异步落盘不阻塞事件循环**：
   - 安全拦截事件追加到日志文件必须使用 `anyio.to_thread.run_sync`，绝不在异步函数中调用同步阻塞写操作；
3. **严格模式启用防护**：
   - 生产环境中建议保持默认宽松模式，只有在金融或高度敏感隔离网络中才建议开启严格模式，避免大批量未知健康巡检指令误触发审批。
