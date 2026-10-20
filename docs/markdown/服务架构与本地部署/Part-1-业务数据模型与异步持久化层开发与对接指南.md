# Part 1: 业务数据模型与异步持久化层开发与对接指南

> **编写日期**：2026-09-26  
> **所属分部**：Part 1（业务数据模型与异步持久化层）  
> **文档定位**：系统性记录 Part 1 核心持久化底座的架构设计、数据表模型规范、Alembic 迁移机制，并为后续模块（Part 2 设备适配、Part 3 规则引擎、Part 4 Temporal 工作流、Part 5 业务 API）提供标准化的数据库接入与会话生命周期消费契约。

---

## 1. 架构定位与数据流总览

Part 1 是整个 HarukazeCockpit 平台的“元数据与事实源枢纽”（Single Source of Truth）。系统采用异步非阻塞架构，基于 **SQLAlchemy 2.0 异步引擎 (Async Engine) + asyncpg 驱动 + PostgreSQL 16** 构建。

### 1.1 数据流拓扑

```text
+---------------------------------------------------------------------------------------+
|                                业务调用方 (API / Worker / Engine)                      |
|   - Part 5 业务 API: 资产 CRUD、规则在线修改、任务状态查询                            |
|   - Part 3 规则同步服务: 冷启动种子校验、Web 配置提取、内存索引重载                   |
|   - Part 4 Temporal Worker: 审计日志写入、工作流步骤执行状态记录                      |
+-------------------------------------------+-------------------------------------------+
                                            |
                                            | 1. 获取会话: get_db_session() / AsyncSessionLocal()
                                            v
+=======================================================================================+
|                   Part 1 异步持久化层核心控制面 (src/backend/app/db/)                 |
|                                                                                       |
|   - 引擎池化连接: AsyncEngine (pool_size=10, max_overflow=20, pool_pre_ping=True)      |
|   - 基础模型与时间戳混入: Base, TimestampMixin                                         |
|   - 迁移状态机: Alembic Async Pipeline (alembic/versions/)                            |
+=======================================================================================+
                                            |
                                            | 2. 映射实体操作 (ORM / Declarative Mapped)
                                            v
+---------------------------------------------------------------------------------------+
|                               PostgreSQL 16 (hzrukaze_core)                           |
|   +-----------------------+   +-----------------------+   +-----------------------+   |
|   |   device_assets       |   |   security_rules      |   |   command_audit_logs  |   |
|   |   (受管设备元数据)    |   |   (安全与审批规则)    |   |   (全链路命令审计记录)|   |
|   +-----------------------+   +-----------------------+   +-----------------------+   |
+---------------------------------------------------------------------------------------+
```

---

## 2. 这个部分怎么做 (Implementation Blueprint)

### 2.1 异步引擎与会话生命周期管理

- **源码位置**：[`src/backend/app/db/session.py`](file:///home/qyc/Dev/AI/HarukazeCockpit/src/backend/app/db/session.py)
- **技术要点**：
  1. **驱动协议**：采用 `postgresql+asyncpg://`，实现纯异步非阻塞通信，与 FastAPI 和 Temporal AsyncIO 事件循环完美对齐；
  2. **连接池弹性调优**：
     - `pool_size=10`：基线常驻连接数，满足日常 Web 查询与后台调度；
     - `max_overflow=20`：并发高峰（如多机批量自动化运维）时自动扩展至最大 30 个物理连接；
     - `pool_pre_ping=True`：每次借出连接前发送探活探测（`SELECT 1`），自动剔除因数据库重启或网络闪断导致的死连接（Zombie Connections）；
  3. **会话配置规范**：
     - `expire_on_commit=False`：事务提交后禁止 ORM 属性过期。这对于异步环境至关重要，避免了在离开会话上下文后异步懒加载引发的 `MissingGreenlet` 运行时错误；
     - `autoflush=False`：显式掌控 SQL Flush 时机，提高批量写入吞吐率。

```python
# src/backend/app/db/session.py 核心片段
engine: AsyncEngine = create_async_engine(
    settings.SQLALCHEMY_DATABASE_URI,
    echo=settings.DEBUG,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)
```

### 2.2 核心模型定义与表结构规范

所有数据表均继承自 `Base`（[`src/backend/app/db/base.py`](file:///home/qyc/Dev/AI/HarukazeCockpit/src/backend/app/db/base.py)）及 `TimestampMixin`，自动获得 `id` 自增主键、`created_at`、`updated_at` 时区时间戳，以及统一的 `to_dict()` 字典序列化能力。

#### 1. 受管设备资产表 (`device_assets`)
- **源码**：[`src/backend/app/models/device.py`](file:///home/qyc/Dev/AI/HarukazeCockpit/src/backend/app/models/device.py)
- **设计决策**：
  - **凭据解耦 (Zero Credential Leakage)**：表内**绝不存放明文密码或私钥**，仅保存 `credential_ref`（如 `secret/devices/node-01`），指向 HashiCorp Vault / OpenBao 密钥库；
  - **分类与分桶字段**：`category`（`server` / `network`）与 `platform`（`ubuntu`, `debian`, `cisco_ios`, `huawei_vrp` 等），为 Part 2 适配器分发与 Part 3 规则索引池分桶提供高基数过滤索引。

| 字段名 | 类型 | 约束 | 业务语义 |
| :--- | :--- | :--- | :--- |
| `id` | `Integer` | PK, 自增 | 内部唯一标识 |
| `name` | `String(128)` | Unique, Index, Not Null | 设备名称或别名 |
| `ip_address`| `String(64)` | Index, Not Null | IPv4 / IPv6 管理地址 |
| `port` | `Integer` | Default: 22, Not Null | 管理端口（SSH / NETCONF） |
| `category` | `String(32)` | Index, Not Null | 资产类型：`server` 或 `network` |
| `platform` | `String(64)` | Index, Not Null | 系统/方言：`ubuntu`, `cisco_ios` 等 |
| `auth_type` | `String(32)` | Default: `private_key` | 鉴权方式：`password`, `private_key` |
| `credential_ref` | `String(255)` | Not Null | OpenBao 凭据路径引用 |
| `status` | `String(32)` | Index, Default: `offline` | 状态：`online`, `offline`, `unreachable` |
| `extra_metadata` | `JSON` | Nullable | 动态扩展标签与设备硬件参数 |

#### 2. 安全与审批规则表 (`security_rules`)
- **源码**：[`src/backend/app/models/security_rule.py`](file:///home/qyc/Dev/AI/HarukazeCockpit/src/backend/app/models/security_rule.py)
- **设计决策**：
  - **Web 运行时权威源 (Live Authority)**：支持管理人员在 Web 驾驶舱动态启停、编辑规则；
  - **分级动作与层级**：`action` 枚举支持 `ALLOW`, `BLOCK`, `REQUIRE_APPROVAL`；`layer` 枚举支持命令级 `command` 与代码级 `code`；
  - **规则正则与理由**：`pattern` 存放预编译正则源字符串，`reason` 存储面向运维人员的拦截与整改指引。

#### 3. 命令执行审计日志表 (`command_audit_logs`)
- **源码**：[`src/backend/app/models/audit_log.py`](file:///home/qyc/Dev/AI/HarukazeCockpit/src/backend/app/models/audit_log.py)
- **设计决策**：
  - **不可篡改全链路追溯**：记录每条命令的下发人 (`operator`)、关联设备 (`device_id`)、全命令字串 (`command`)、安全判定结果 (`judgment_action`) 与命中规则 ID (`matched_rule_id`)；
  - **端到端分布式链路**：包含 `trace_id`，直接关联 Temporal Workflow Execution ID 或外部 OpenTelemetry Trace；
  - **外键级联保护**：设备删除时设置 `ondelete="SET NULL"`，确保审计历史记录永久不可丢失。

### 2.3 数据库迁移流水线 (Alembic Pipeline)

- **位置**：`src/backend/alembic/`
- **支持异步迁移**：在 `alembic/env.py` 中使用 `async_engine_from_config` 与 `connection.run_sync(do_run_migrations)` 实现了异步原生适配。
- **基线迁移脚本**：`alembic/versions/b5c991cacb00_init_core_tables.py`，完整定义了初始三张数据表及其复合索引。

---

## 3. 怎么和这个部分对接 (Integration & Consumption Contracts)

### 3.1 会话获取契约：FastAPI 路由依赖注入

在 Part 5 的 RESTful API 路由中，通过 FastAPI 依赖注入系统统一获取与释放会话：

```python
from collections.abc import AsyncGenerator
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db_session
from app.models.device import DeviceAsset

router = APIRouter(prefix="/devices", tags=["Devices"])

@router.get("/{device_id}")
async def get_device(
    device_id: int,
    session: AsyncSession = Depends(get_db_session),
):
    """通过主键获取受管设备元数据。"""
    query = select(DeviceAsset).where(DeviceAsset.id == device_id)
    result = await session.execute(query)
    device = result.scalar_one_or_none()
    
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Device {device_id} not found",
        )
    return device.to_dict()
```

### 3.2 会话获取契约：后台任务 / Temporal Activity / 独立脚本

在非 HTTP 触发的后台进程（如 Part 4 Temporal Activity 或 Part 3 规则冷启动同步）中，通过异步上下文管理器显式管控会话：

```python
from app.db.session import AsyncSessionLocal
from app.models.audit_log import CommandAuditLog

async def record_audit_entry(
    trace_id: str,
    device_id: int,
    operator: str,
    cmd: str,
    action: str,
    exit_code: int,
    duration_ms: int,
    raw_log_path: str,
) -> int:
    """持久化单条命令执行审计记录。"""
    async with AsyncSessionLocal() as session:
        audit_entry = CommandAuditLog(
            trace_id=trace_id,
            device_id=device_id,
            operator=operator,
            command=cmd,
            judgment_action=action,
            exit_code=exit_code,
            duration_ms=duration_ms,
            log_file_path=raw_log_path,
        )
        session.add(audit_entry)
        await session.commit()
        await session.refresh(audit_entry)
        return audit_entry.id
```

### 3.3 与 Part 3 规则引擎的对接契约

Part 3 的 `RuleSyncService`（[`src/backend/app/rules/sync.py`](file:///home/qyc/Dev/AI/HarukazeCockpit/src/backend/app/rules/sync.py)）依赖 Part 1 的 `security_rules` 表完成冷启动与热刷新：

```python
from sqlalchemy import select
from app.models.security_rule import SecurityRule

async def fetch_active_rules(session: AsyncSession) -> list[SecurityRule]:
    """供规则引擎拉取数据库最新启用规则，重构内存正则索引池。"""
    query = select(SecurityRule).where(SecurityRule.enabled.is_(True))
    result = await session.execute(query)
    return list(result.scalars().all())
```

---

## 4. 关键避坑与异常处理规范

1. **绝对禁止阻塞调用**：
   - 严禁在异步函数中调用同步阻塞的 `session.execute()`，所有数据库 IO 必须带 `await`。
2. **多并发事务处理与重试**：
   - 在高并发写入（如同时有数十台设备完成巡检并批量写入审计日志）时，使用显式 `try...except SQLAlchemyError` 并执行 `await session.rollback()`，防止连接污染池中上下文。
3. **健康检查集成**：
   - 框架提供了轻量探活方法 `await check_db_connection()`（[`src/backend/app/db/session.py`](file:///home/qyc/Dev/AI/HarukazeCockpit/src/backend/app/db/session.py)），可直接挂载到 `/api/v1/health` 探针中。
