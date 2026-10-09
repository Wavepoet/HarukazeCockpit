"""Seed initial demonstration active records into PostgreSQL for Live mode."""

import asyncio
import logging
from sqlalchemy import select
from app.db.session import AsyncSessionLocal, close_db_engine
from app.models.device import DeviceAsset
from app.models.change_run import ChangeRun
from app.models.audit_log import CommandAuditLog

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("seed_demo_data")


async def seed() -> None:
    async with AsyncSessionLocal() as session:
        # 1. 确保核心设备存在
        device_res = await session.execute(
            select(DeviceAsset).where(DeviceAsset.name == "demo-cisco-core-01")
        )
        cisco_device = device_res.scalar_one_or_none()
        if not cisco_device:
            logger.warning("demo-cisco-core-01 not found, checking demo-linux-edge-01")
            edge_res = await session.execute(
                select(DeviceAsset).where(DeviceAsset.name == "demo-linux-edge-01")
            )
            cisco_device = edge_res.scalar_one_or_none()

        device_id = cisco_device.id if cisco_device else 1

        # 2. 注入活跃待审批工单 (AWAITING_APPROVAL)
        trace_id = "wf-cisco-bgp-8821"
        run_res = await session.execute(
            select(ChangeRun).where(ChangeRun.trace_id == trace_id)
        )
        existing_run = run_res.scalar_one_or_none()
        if not existing_run:
            run = ChangeRun(
                trace_id=trace_id,
                device_id=device_id,
                operator="Agent-Network",
                status="AWAITING_APPROVAL",
                current_step="production_gate_approval",
                progress=50,
                commands_count=2,
                snapshot_diff_ref="sha256:7f8e12a9b391c4d8e0fa",
                log_file_path="data/logs/term-session-8821.log",
                error_summary="高危 BGP Route-Map 扩散变更，触发生产安全防线挂起，等待操作员核准放行",
            )
            session.add(run)
            logger.info("Inserted active ChangeRun %s", trace_id)
        else:
            logger.info("ChangeRun %s already exists", trace_id)

        # 3. 注入真实命令审计记录 (ALLOW, BLOCK, REQUIRE_APPROVAL)
        audit_samples = [
            {
                "trace_id": trace_id,
                "device_id": device_id,
                "operator": "Agent-Network",
                "command": "neighbor 10.10.1.2 route-map PREF_PRIMARY in",
                "matched_rule_id": "CMD_APPROVAL_HIGH_RISK",
                "judgment_action": "REQUIRE_APPROVAL",
                "exit_code": None,
                "duration_ms": 14,
            },
            {
                "trace_id": "wf-audit-blk-001",
                "device_id": device_id,
                "operator": "sre-admin",
                "command": "rm -rf /",
                "matched_rule_id": "CMD-LNX-001",
                "judgment_action": "BLOCK",
                "exit_code": 1,
                "duration_ms": 3,
            },
            {
                "trace_id": "wf-audit-alw-002",
                "device_id": device_id,
                "operator": "sre-admin",
                "command": "show ip bgp summary",
                "matched_rule_id": None,
                "judgment_action": "ALLOW",
                "exit_code": 0,
                "duration_ms": 22,
            },
            {
                "trace_id": "wf-audit-alw-003",
                "device_id": device_id,
                "operator": "Agent-Server",
                "command": "iptables -F",
                "matched_rule_id": "CMD-LNX-006",
                "judgment_action": "REQUIRE_APPROVAL",
                "exit_code": None,
                "duration_ms": 9,
            },
        ]

        for s in audit_samples:
            existing_audit = (
                await session.execute(
                    select(CommandAuditLog).where(
                        CommandAuditLog.trace_id == s["trace_id"]
                    )
                )
            ).scalar_one_or_none()
            if not existing_audit:
                log_entry = CommandAuditLog(
                    trace_id=s["trace_id"],
                    device_id=s["device_id"],
                    operator=s["operator"],
                    command=s["command"],
                    matched_rule_id=s["matched_rule_id"],
                    judgment_action=s["judgment_action"],
                    exit_code=s["exit_code"],
                    duration_ms=s["duration_ms"],
                    log_file_path=f"data/logs/{s['trace_id']}.log",
                )
                session.add(log_entry)
                logger.info("Inserted CommandAuditLog %s", s["trace_id"])

        await session.commit()
        logger.info("Demo data seeding completed successfully.")

    await close_db_engine()


if __name__ == "__main__":
    asyncio.run(seed())
