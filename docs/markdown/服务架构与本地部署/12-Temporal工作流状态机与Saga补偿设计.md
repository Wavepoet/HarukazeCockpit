# HarukazeCockpit Temporal 工作流状态机与 Saga 补偿设计

> **版本**：v1.0.0  
> **编写日期**：2026-09-29  
> **所属分部**：Part 4 (长任务持久化与恢复、分布式 Saga 编排、Worker 拓扑)  
> **设计定位**：混合基础设施异构变更核心状态机、人工审批长等待背压防护、操作员前置确认的 Saga 逆向补偿与整机 Replace 级联设计

---

## 目录

- [一、 架构背景与长任务挑战](#一-架构背景与长任务挑战)
- [二、 核心设计铁律与准则](#二-核心设计铁律与准则)
- [三、 状态机生命周期与分层时序](#三-状态机生命周期与分层时序)
- [四、 人机协同长等待与容量背压驱逐机制](#四-人机协同长等待与容量背压驱逐机制)
- [五、 分布式 Saga 事务补偿与操作员确认门禁](#五-分布式-saga-事务补偿与操作员确认门禁)
- [六、 网络设备回滚多级级联恢复机制](#六-网络设备回滚多级级联恢复机制)
- [七、 Worker 进程双轨运行拓扑 (独立 vs 内嵌)](#七-worker-进程双轨运行拓扑-独立-vs-内嵌)
- [八、 接口契约、Signals 与 Queries 定义](#八-接口契约signals-与-queries-定义)
- [九、 重放确定性 (Determinism) 与容灾恢复保证](#九-重放确定性-determinism-与容灾恢复保证)

---

## 一、 架构背景与长任务挑战

在 `HarukazeCockpit` 纳管的异构基础设施（Linux 服务器集群 + 多品牌网络设备）中，运维任务具有显著区别于常规 Web 业务的长周期与高风险属性：
1. **任务跨天与人工审查**：网络核心割接、系统内核参数调整等敏感操作常常触碰安全红线（`REQUIRE_APPROVAL`），需要等待业务专家、运维负责人甚至多方跨时区会签，长达数小时至数天；
2. **瞬态网络与进程不稳定**：操作过程中可能遭遇 Worker 容器重启、调度节点漂移或 SSH 交互闪断。常规内存任务队列（如基于内存的 Celery 或 BackgroundTasks）会丢失当前执行上下文，导致设备处于半配置的“悬挂”状态；
3. **盲目自动回滚的次生灾害**：在传统自动化系统中，一旦某一步骤报错，程序往往自作主张发起逆向清除。然而在网络割接场景下，部分命令生效可能已引起拓扑倒换，盲目粗暴的回滚反而可能彻底切断管理通道或导致双主脑裂。

因此，系统选用 **Temporal** 作为持久化协调底座，自研 `DeviceChangeWorkflow` 与一系列原子 Activity，构建高可用、防漂移、具备人工前置确认的工业级状态机。

---

## 二、 核心设计铁律与准则

1. **确定性重放隔离（Strict Determinism Isolation）**：
   - Workflow 函数内部必须是纯粹、确定性的状态推进逻辑。严禁在 Workflow 内直接执行网络 I/O、数据库读写、随机数生成或系统时间获取。
   - 所有具备外部副作用的交互（快照采集、规则预检、命令下发、回滚执行、审计落库）严格封装为独立 Temporal Activity。
2. **默认无超时挂起，依托背压容量熔断（Indefinite Wait with Capacity Backpressure）**：
   - 处于待审批状态的工作流默认**无限期挂起**（`workflow.wait_condition`），不设置硬编码的 24h 自动取消，完全尊重企业真实割接窗口。
   - 为防止无用审批无限堆积耗尽队列资源，系统引入后端背压阈值 `TEMPORAL_MAX_PENDING_APPROVALS`（默认 200）。当挂起队列超标时，依据先进先出（FIFO）将最旧的未审批任务平滑标记为 `EXPIRED`。
3. **审批唤醒后的环境指纹二次校验（Post-Approval Drift Verification）**：
   - 当审批通过唤醒工作流时，严禁直接执行命令。工作流必须重新采集设备快照，比对当前状态哈希与发起审批时的基线哈希，一旦检测到环境漂移（Drift）立刻中止并报警。
4. **Saga 补偿绝对禁止自作主张（Pre-Rollback Operator Confirmation Gate）**：
   - **核心安全铁律**：执行 Activity 出现异常或阻断时，工作流**绝不立即执行回滚**！
   - 系统必须停机挂起并冻结事故现场，向操作员发出回滚确认请求。唯有在操作员人工确认后，方可启动 Saga 逆向补偿；若操作员拒绝回滚，则冻结在故障现场以便人工排障。
5. **网络回滚两级级联：整机 Replace 优先，逆向 No 脚本兜底**：
   - 方式 1（快照覆盖）：对支持整机替换的交换机/路由器（Cisco/Arista `configure replace`、Huawei `rollback configuration`），绝对优先下发整机文件替换，达成毫秒级、空格级绝对精准复原；
   - 方式 2（逆向补偿脚本）：若设备不支持整机替换或替换指令执行报错，自动平滑降级调用沙箱计算生成的逆向 `no` / `undo` 指令块分步回退。

---

## 三、 状态机生命周期与分层时序

### 1. 生命周期状态转换图

```mermaid
stateDiagram-v2
    [*] --> PRE_CHECK: 启动工作流
    PRE_CHECK --> RULE_EVAL: 采集前置快照 (留空则跳过)
    
    state RULE_EVAL {
        [*] --> Evaluating
        Evaluating --> PASSED: 放行
        Evaluating --> REQUIRE_APPROVAL: 触发人工审批
        Evaluating --> BLOCKED: 规则高危阻断
    }

    BLOCKED --> FAILED: 记录审计并终止
    
    REQUIRE_APPROVAL --> AWAITING_APPROVAL: 挂起等待 Signal
    AWAITING_APPROVAL --> EXPIRED: 超过容量背压阈值 (FIFO 淘汰)
    AWAITING_APPROVAL --> DRIFT_CHECK: 收到 Approval Signal
    
    DRIFT_CHECK --> DRIFT_ABORT: 哈希不一致 (发生环境漂移)
    DRIFT_CHECK --> EXECUTING: 哈希一致，放行执行
    
    PASSED --> EXECUTING: 直接执行变更命令
    
    state EXECUTING {
        [*] --> Dispatching
        Dispatching --> ExecSuccess: 全部命令执行成功
        Dispatching --> ExecFailure: 命令执行报错或中断
    }
    
    ExecSuccess --> POST_CHECK: 采集后置快照并计算 Diff
    POST_CHECK --> COMPLETED: 记录审计，变更成功
    
    ExecFailure --> AWAITING_ROLLBACK_CONFIRM: 冻结现场，通知操作员
    AWAITING_ROLLBACK_CONFIRM --> ROLLED_BACK: 操作员确认回滚 -> 执行 Cascade 补偿
    AWAITING_ROLLBACK_CONFIRM --> MANUAL_INTERVENTION: 操作员拒绝回滚 -> 保持现场
    
    COMPLETED --> [*]
    FAILED --> [*]
    EXPIRED --> [*]
    DRIFT_ABORT --> [*]
    ROLLED_BACK --> [*]
    MANUAL_INTERVENTION --> [*]
```

---

## 四、 人机协同长等待与容量背压驱逐机制

### 1. 为什么采用持续挂起而不是任意超时？
在现实数据中心运维中，复杂的维护窗口由变更委员会（CAB）审核，审批流程可能跨越周末或长假。如果系统在 24 小时后自作主张将任务置为超时失败，操作员就必须重新填写工单、重新生成上下文并重新评估，极大增加了流程摩擦。
因此，`DeviceChangeWorkflow` 使用 Temporal 原生的 `workflow.wait_condition(lambda: self.approval_decision is not None)` 进行挂起，在挂起期间不占用任何线程、数据库连接或 SSH 会话，资源消耗为零。

### 2. 容量背压与先进先出淘汰（FIFO Eviction）
为防止由于大量历史废弃审批导致的“僵尸工作流”堆积，平台通过配置项统一约束：
```python
# app/core/config.py
TEMPORAL_MAX_PENDING_APPROVALS: int = 200
```
- **检测机制**：每次有新的变更请求进入 `REQUIRE_APPROVAL` 状态时，检查当前系统内处于 `AWAITING_APPROVAL` 的工作流总数；
- **淘汰策略**：当挂起总数达到该阈值时，自动寻找发起时间最久（Oldest）的待审批任务，向其发送 `expire_signal`，工作流优雅转移至 `EXPIRED` 归档状态并释放资源。该参数无需暴露在前端界面，由后端根据系统容量稳健调节。

### 3. 唤醒后防漂移检测（Anti-Drift Guard）
从提交审批到操作员点击批准，设备现状可能已被其他管理员修改。
1. 工作流在发起审批时记录快照哈希 `pre_hash = snapshot_pre.config_hash`；
2. 收到审批通过信号后，立刻调用 `SnapshotActivity` 获取最新状态 `verify_snapshot`；
3. 比对 `verify_snapshot.config_hash == pre_hash`：
   - **一致**：放行进入执行阶段；
   - **不一致**：记录告警日志并触发 `EnvironmentDriftAlert`，将状态标记为 `DRIFT_ABORT`，强制终止执行，防止在已变异的底座上叠加错误配置。

---

## 五、 分布式 Saga 事务补偿与操作员确认门禁

### 1. 为什么坚决推行“操作员确认后回滚”？
在分布式事务理论中，自动 Saga 补偿常用于无状态微服务（如扣款失败自动退款）。但**基础设施变更具备物理破坏性与外部强依赖**：
- 如果一条链路聚合命令已经下发，对端交换机已同步发生倒换，此时强行自动执行逆向命令，可能直接导致双端链路震荡瘫痪；
- 部分命令报错可能仅仅是返回码非零（例如警告信息），实际上配置已经部分生效，立刻无脑回滚可能引发二次故障。

**HarukazeCockpit 铁律**：执行失败后，工作流执行现场冻结，发出告警通知并进入 `AWAITING_ROLLBACK_CONFIRM` 挂起状态。操作员登录 Web HUD 审查失败详情后，可明确选择：
- **【确认回滚】**：向工作流发送 `confirm_rollback(approved=True)`，触发回滚补偿链路；
- **【保持现场/人工接管】**：向工作流发送 `confirm_rollback(approved=False)`，工作流终止并标记为 `MANUAL_INTERVENTION`，设备保持当前现场，交由工程师直接通过 SSH 接管分析。

### 2. 双模式回滚支持（Dual-Mode Rollback）
系统支持根据设备属性与场景灵活配置补偿模式：
- **模式 1：快照基线覆盖（Mode 1: Snapshot-based Baseline, 默认）**
  - 利用变更前采集的基线快照作为黄金基准，进行配置覆盖还原。
- **模式 2：声明式逆向命令（Mode 2: Declarative Do/Undo Sequence）**
  - 用户或 Agent 在发起变更时预先指定每一条正向命令的对应逆向撤销命令列表（例如：`ip route 10.0.0.0/8 1.1.1.1` 对应逆向 `no ip route 10.0.0.0/8 1.1.1.1`）。

---

## 六、 网络设备回滚多级级联恢复机制

针对异构品牌网络设备（Cisco IOS/NX-OS、Huawei VRP、Arista EOS 等），平台在 `RollbackActivity` 中实行两级级联兜底策略：

```text
+-------------------------------------------------------------------------+
|                  网络设备回滚执行活动 (RollbackActivity)                 |
+-------------------------------------------------------------------------+
                                    |
                                    v
            +------------------------------------------------+
            |  第 1 优先级：整机配置替换 (Configure Replace)  |
            +------------------------------------------------+
                                    |
                    +---------------+---------------+
                    |                               |
                 [成功]                          [失败/不支持]
                    |                               |
                    v                               v
            +---------------+       +------------------------------------+
            | 恢复成功完成   |       | 第 2 优先级：沙箱逆向 No 脚本降级   |
            +---------------+       +------------------------------------+
                                                    |
                                    +---------------+---------------+
                                    |                               |
                                 [成功]                          [失败]
                                    |                               |
                                    v                               v
                            +---------------+               +--------------------+
                            | 恢复成功完成   |               | 触发熔断保护        |
                            +---------------+               | - 状态: COMPENSATE_FAILED
                                                            | - 设备锁定: maintenance
                                                            | - 发出 P0 级严重告警 |
                                                            +--------------------+
```

### 1. 第 1 级：整机原子替换（Priority 1: Full Replace）
- **思科/Arista 规范**：下发 `configure replace flash:hz_pre_{trace_id}.cfg force`。该命令由交换机底层固件执行纯净的比对与原子替换，不会断开 SSH 会话，且能彻底抹杀任何非预期配置；
- **华为 VRP 规范**：下发 `rollback configuration to file hz_pre_{trace_id}.cfg`；
- **Linux 规范**：针对受管配置文件执行 `cp /var/backups/hz_pre_{trace_id}.conf /etc/...`。

### 2. 第 2 级：沙箱逆向脚本降级（Priority 2: Sandboxed Inverse Script Fallback）
- 若设备无本地存储空间（Flash 满）、不支持 Replace 语法、或第一级执行报错，系统自动激活第二级；
- 调用 `hzrukaze-sandbox-network` 容器，利用 `ciscoconfparse` 计算出变更前与变更后的层级语法树 Diff，自动生成带严格层级缩进与退出指令的 `no` / `undo` 脚本；
- 通过 `CommandGateway` 逐行有序下发逆向脚本。

### 3. 熔断隔离保护（Circuit Breaker）
若两级回滚均遭遇失败，为防止硬件进一步损坏或陷入失联状态，系统触发熔断机制：
1. 工作流状态标记为 `COMPENSATE_FAILED`；
2. 自动修改资产表中该设备状态为 `maintenance`（维护锁定，拒绝接受任何常规运维变更）；
3. 向 Web 驾驶舱和审计系统发送 P0 级灾难告警，等待管理员物理排查。

---

## 七、 Worker 进程双轨运行拓扑 (独立 vs 内嵌)

为了同时兼顾生产高并发水平扩展与本地零摩擦开发体验，Part 4 采用双轨 Worker 拓扑设计：

```text
                        +----------------------------+
                        |   Temporal Server (7233)   |
                        +----------------------------+
                                      |
                     [Task Queue: hzrukaze-ops-queue]
                                      |
         +----------------------------+----------------------------+
         |                                                         |
         v                                                         v
+----------------------------------+             +----------------------------------+
|      [模式 A: 独立 CLI Worker]     |             |      [模式 B: 内嵌 Lifespan]     |
| 启动: python -m app.temporal.worker|             | 配置: EMBEDDED_WORKER=true       |
| 特性: 独立容器、多实例、抗物理崩溃   |             | 特性: 与 FastAPI 同进程异步协程   |
| 场景: 生产与预发环境部署             |             | 场景: 本地一键开发、CI 流水线测试 |
+----------------------------------+             +----------------------------------+
```

### 1. 独立运行模式（Production Standalone CLI）
- 入口：`src/backend/app/temporal/worker.py`；
- 启动命令：`uv run python -m app.temporal.worker`；
- 行为：独立建立数据库连接池、注册全套 Activities 与 Workflows、监听 OS 信号（`SIGINT`/`SIGTERM`）实现平滑关机，生产环境中由 Docker Compose 多副本部署。

### 2. 内嵌运行模式（Development Embedded Worker）
- 开关：`src/backend/app/core/config.py` 中的 `EMBEDDED_WORKER: bool = False`；
- 行为：在 `src/backend/app/main.py` 的 FastAPI Lifespan 启动生命周期中，若检测到该开关为 `True`，则通过 `asyncio.create_task` 在后台启动 Worker 协程；
- 优势：开发者在本地只需运行 `uv run uvicorn app.main:app`，即可单终端同时调试 API 与执行 Temporal 工作流，完全省去多开窗口与多进程维护成本。

---

## 八、 接口契约、Signals 与 Queries 定义

### 1. 工作流输入与输出数据模型 (`app/temporal/schemas.py`)

```python
class ChangePhase(str, Enum):
    INIT = "INIT"
    PRE_CHECK = "PRE_CHECK"
    RULE_EVAL = "RULE_EVAL"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    DRIFT_CHECK = "DRIFT_CHECK"
    EXECUTING = "EXECUTING"
    POST_CHECK = "POST_CHECK"
    AWAITING_ROLLBACK_CONFIRM = "AWAITING_ROLLBACK_CONFIRM"
    ROLLING_BACK = "ROLLING_BACK"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    EXPIRED = "EXPIRED"
    DRIFT_ABORT = "DRIFT_ABORT"
    ROLLED_BACK = "ROLLED_BACK"
    MANUAL_INTERVENTION = "MANUAL_INTERVENTION"
    COMPENSATE_FAILED = "COMPENSATE_FAILED"

class DeviceChangeInput(BaseModel):
    trace_id: str
    device_id: int
    commands: list[str]
    operator: str
    rollback_mode: str = "snapshot" # "snapshot" or "declarative"
    undo_commands: list[str] = Field(default_factory=list)

class DeviceChangeResult(BaseModel):
    trace_id: str
    final_status: ChangePhase
    pre_snapshot_hash: str | None = None
    post_snapshot_hash: str | None = None
    command_outputs: list[dict] = Field(default_factory=list)
    error_message: str | None = None
```

### 2. Signals 交互契约
1. **`approval_decision(decision: ApprovalSignalInput)`**
   - 载荷：`decision: str` ("APPROVED" 或 "REJECTED")、`approver: str`、`reason: str`；
   - 作用：唤醒处于 `AWAITING_APPROVAL` 阶段的工作流。
2. **`confirm_rollback(decision: RollbackConfirmSignalInput)`**
   - 载荷：`confirmed: bool` (True 确认执行回滚，False 保持现场)、`operator: str`；
   - 作用：唤醒处于 `AWAITING_ROLLBACK_CONFIRM` 阶段的工作流。
3. **`expire_signal()`**
   - 作用：当队列背压超标时，由调度器主动向最旧的待审批工作流发送淘汰信号，令其优雅归档为 `EXPIRED`。

### 3. Queries 查询契约
1. **`get_current_status() -> WorkflowStatusView`**
   - 返回当前阶段（Phase）、各步骤耗时、当前等待的审批或回滚确认上下文。
2. **`get_execution_progress() -> int`**
   - 返回 0~100 的整数百分比进度，供 Web HUD 仪表盘实时渲染进度条。

---

## 九、 重放确定性 (Determinism) 与容灾恢复保证

1. **确定性限制遵循**：
   - 严禁使用 `time.sleep()`，必须使用 `await workflow.sleep()`；
   - 严禁使用 `datetime.now()`，必须使用 `workflow.now()`；
   - 严禁在 Workflow 逻辑中引入线程锁、全局可变模块变量或本地文件操作。
2. **幂等性保障**：
   - 每个命令下发 Activity 均携带 `(trace_id, step_index)` 作为幂等主键；
   - 若 Activity 因网络抖动重试，数据库先检查该 `step_index` 是否已存在执行记录，避免对目标设备下发重复配置。
3. **断电与重启恢复**：
   - 无论何时重启 Worker 或宿主机，Temporal 会自动基于历史事件流（Event History）重放状态机。已成功的 Activity 直接回放缓存结果，精准从未完成处继续推进，实现真正意义上的生产级自愈能力。
