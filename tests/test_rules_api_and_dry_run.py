"""Unit and integration tests for security rules CRUD, sync, and dry-run simulation APIs."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
from httpx import ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.v1.rules import get_dry_run_service, get_rule_sync_service
from app.db.base import Base
from app.db.session import get_db_session
from app.main import app
from app.models.device import DeviceAsset
from app.rules.dry_run import DryRunResult, DryRunService
from app.rules.models import VerdictAction
from app.rules.sync import RuleSyncService


@asynccontextmanager
async def init_test_db() -> AsyncGenerator[async_sessionmaker[AsyncSession], None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    yield session_factory
    await engine.dispose()


@pytest.mark.asyncio
async def test_rules_crud_and_sync_api_workflow():
    async with init_test_db() as session_factory:
        mock_sync_service = MagicMock(spec=RuleSyncService)
        mock_sync_service.refresh_engine_from_db = AsyncMock(return_value=None)
        mock_sync_service.seed_rules_from_yaml = AsyncMock(return_value=(5, 0))
        mock_sync_service.export_rules_to_yaml = AsyncMock(return_value=5)

        async def override_get_db():
            async with session_factory() as session:
                try:
                    yield session
                    await session.commit()
                except Exception:
                    await session.rollback()
                    raise

        app.dependency_overrides[get_db_session] = override_get_db
        app.dependency_overrides[get_rule_sync_service] = lambda: mock_sync_service

        transport = ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            # 1. Initially GET /api/v1/rules is empty
            res_empty = await client.get("/api/v1/rules")
            assert res_empty.status_code == 200
            assert res_empty.json()["total"] == 0

            # 2. POST /api/v1/rules -> Create new security rule
            create_payload = {
                "rule_id": "SEC-TEST-001",
                "name": "Block root deletion",
                "category": "command",
                "platform": "linux",
                "pattern": r"^rm\s+-rf\s+/",
                "action": "BLOCK",
                "risk_level": "CRITICAL",
                "description": "Prevent accidental destruction of root file system",
                "enabled": True,
            }
            res_create = await client.post("/api/v1/rules", json=create_payload)
            assert res_create.status_code == 201
            rule_data = res_create.json()
            assert rule_data["rule_id"] == "SEC-TEST-001"
            assert rule_data["action"] == "BLOCK"
            rule_db_id = rule_data["id"]

            # 3. POST duplicate rule_id -> 409 Conflict
            res_dup = await client.post("/api/v1/rules", json=create_payload)
            assert res_dup.status_code == 409

            # 4. GET /api/v1/rules with filters
            res_list = await client.get("/api/v1/rules?category=command&action=BLOCK")
            assert res_list.status_code == 200
            assert res_list.json()["total"] == 1
            assert res_list.json()["items"][0]["rule_id"] == "SEC-TEST-001"

            # 5. GET /api/v1/rules/{rule_id} by string rule_id and by integer ID
            res_by_str = await client.get("/api/v1/rules/SEC-TEST-001")
            assert res_by_str.status_code == 200
            assert res_by_str.json()["name"] == "Block root deletion"

            res_by_id = await client.get(f"/api/v1/rules/{rule_db_id}")
            assert res_by_id.status_code == 200
            assert res_by_id.json()["rule_id"] == "SEC-TEST-001"

            # Non-existent rule -> 404
            res_not_found = await client.get("/api/v1/rules/NON-EXISTENT")
            assert res_not_found.status_code == 404

            # 6. PUT /api/v1/rules/{rule_id} -> Update rule
            update_payload = {
                "name": "Block root deletion (Updated)",
                "risk_level": "HIGH",
                "enabled": False,
            }
            res_update = await client.put("/api/v1/rules/SEC-TEST-001", json=update_payload)
            assert res_update.status_code == 200
            updated_data = res_update.json()
            assert updated_data["name"] == "Block root deletion (Updated)"
            assert updated_data["risk_level"] == "HIGH"
            assert updated_data["enabled"] is False

            # 7. POST /api/v1/rules/sync -> yaml_to_db and db_to_yaml
            res_sync_import = await client.post("/api/v1/rules/sync?direction=yaml_to_db")
            assert res_sync_import.status_code == 200
            assert res_sync_import.json()["inserted_or_updated"] == 5

            res_sync_export = await client.post("/api/v1/rules/sync?direction=db_to_yaml")
            assert res_sync_export.status_code == 200
            assert res_sync_export.json()["exported_rules_count"] == 5

            # 8. DELETE /api/v1/rules/{rule_id}
            res_del = await client.delete("/api/v1/rules/SEC-TEST-001")
            assert res_del.status_code == 204

            # Verify deleted -> 404
            res_after_del = await client.get("/api/v1/rules/SEC-TEST-001")
            assert res_after_del.status_code == 404

        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_rules_dry_run_simulation():
    async with init_test_db() as session_factory:
        # Pre-seed a test device
        async with session_factory() as session:
            device = DeviceAsset(
                name="cisco-core-01",
                ip_address="10.0.0.1",
                port=22,
                category="network",
                platform="cisco",
                auth_type="password",
                credential_ref="secret/devices/cisco-core-01",
            )
            session.add(device)
            await session.commit()
            await session.refresh(device)
            device_id = device.id

        mock_dry_run_service = MagicMock(spec=DryRunService)

        def mock_simulate(request):
            if "rm -rf" in request.command or "erase" in request.command:
                return DryRunResult(
                    command=request.command,
                    action=VerdictAction.BLOCK,
                    risk_level="CRITICAL",
                    matched_rule_id="RULE-BLK-01",
                    matched_rule_name="Critical Block Rule",
                    reason="Destructive command strictly prohibited",
                    duration_us=42.0,
                    trace_summary="Matched BLOCK",
                )
            if "reboot" in request.command:
                return DryRunResult(
                    command=request.command,
                    action=VerdictAction.REQUIRE_APPROVAL,
                    risk_level="HIGH",
                    matched_rule_id="RULE-APP-01",
                    matched_rule_name="Approval Required Rule",
                    reason="Host reboot requires operator signoff",
                    duration_us=35.0,
                    trace_summary="Matched REQUIRE_APPROVAL",
                )
            return DryRunResult(
                command=request.command,
                action=VerdictAction.ALLOW,
                risk_level="INFO",
                matched_rule_id=None,
                matched_rule_name=None,
                reason="Default allow policy",
                duration_us=18.0,
                trace_summary="Allowed",
            )

        mock_dry_run_service.simulate = MagicMock(side_effect=mock_simulate)

        async def override_get_db():
            async with session_factory() as session:
                try:
                    yield session
                    await session.commit()
                except Exception:
                    await session.rollback()
                    raise

        app.dependency_overrides[get_db_session] = override_get_db
        app.dependency_overrides[get_dry_run_service] = lambda: mock_dry_run_service

        transport = ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            # 1. Dry run with mixed commands including BLOCK
            req_payload_block = {
                "commands": ["uptime", "rm -rf /data", "ls -la"],
                "category": "command",
                "device_id": device_id,
            }
            res_block = await client.post("/api/v1/rules/dry-run", json=req_payload_block)
            assert res_block.status_code == 200
            data_block = res_block.json()
            assert data_block["verdict"] == "BLOCK"
            assert data_block["risk_level"] == "CRITICAL"
            assert data_block["evaluated_count"] == 3
            assert "RULE-BLK-01" in data_block["matched_rules"]
            assert len(data_block["details"]) == 3

            # 2. Dry run with REQUIRE_APPROVAL
            req_payload_approval = {
                "commands": ["uptime", "reboot"],
                "category": "command",
            }
            res_approval = await client.post("/api/v1/rules/dry-run", json=req_payload_approval)
            assert res_approval.status_code == 200
            data_approval = res_approval.json()
            assert data_approval["verdict"] == "REQUIRE_APPROVAL"
            assert data_approval["risk_level"] == "HIGH"
            assert "RULE-APP-01" in data_approval["matched_rules"]

            # 3. Dry run with safe commands -> ALLOW
            req_payload_allow = {
                "commands": ["uptime", "uname -a"],
                "category": "command",
            }
            res_allow = await client.post("/api/v1/rules/dry-run", json=req_payload_allow)
            assert res_allow.status_code == 200
            data_allow = res_allow.json()
            assert data_allow["verdict"] == "ALLOW"
            assert data_allow["risk_level"] == "INFO"
            assert len(data_allow["matched_rules"]) == 0

        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_rules_groups_endpoint_and_device_overrides():
    """Verify GET /api/v1/rules/groups and dry-run with device-level overrides."""
    async with init_test_db() as session_factory:
        async def override_get_db():
            async with session_factory() as session:
                try:
                    yield session
                    await session.commit()
                except Exception:
                    await session.rollback()
                    raise

        app.dependency_overrides[get_db_session] = override_get_db

        transport = ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            # 1. Test GET /api/v1/rules/groups returns built-in groups
            res_groups = await client.get("/api/v1/rules/groups")
            assert res_groups.status_code == 200
            groups = res_groups.json()
            assert len(groups) == 12
            group_ids = [g["id"] for g in groups]
            assert "linux_baseline" in group_ids
            assert "lethal_defense" in group_ids
            assert "readonly_inspection" in group_ids
            assert "container_ops" in group_ids
            assert "server_network_defense" in group_ids
            assert "routing_protocol_defense" in group_ids

            # 2. Create device with custom extra_rules in extra_metadata
            async with session_factory() as session:
                dev = DeviceAsset(
                    name="isolated-db-01",
                    category="server",
                    platform="linux",
                    ip_address="10.0.0.99",
                    port=22,
                    credential_ref="vault/db01",
                    status="online",
                    extra_metadata={
                        "rule_groups": ["linux_baseline"],
                        "extra_rules": [
                            {
                                "id": "DEV-EXT-FLUSH",
                                "name": "Block iptables flush on this specific machine",
                                "pattern": r"^iptables\s+-F",
                                "action": "BLOCK",
                                "risk_level": "CRITICAL",
                                "reason": "Firewall state protected by device policy",
                            }
                        ],
                    },
                )
                session.add(dev)
                await session.commit()
                await session.refresh(dev)
                dev_id = dev.id

            # 3. Test dry-run with device_id inherits extra_rules
            res_dry = await client.post(
                "/api/v1/rules/dry-run",
                json={
                    "commands": ["iptables -F"],
                    "device_id": dev_id,
                },
            )
            assert res_dry.status_code == 200
            res_json = res_dry.json()
            assert res_json["verdict"] == "BLOCK"
            assert "DEV-EXT-FLUSH" in res_json["matched_rules"]
            assert res_json["details"][0]["action"] == "BLOCK"

        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_custom_rule_groups_crud_and_unbind():
    async with init_test_db() as session_factory:
        async def override_get_db():
            async with session_factory() as session:
                try:
                    yield session
                    await session.commit()
                except Exception:
                    await session.rollback()
                    raise

        app.dependency_overrides[get_db_session] = override_get_db

        transport = ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            # 1. GET /api/v1/rules/groups returns built-ins with concise names
            res_groups = await client.get("/api/v1/rules/groups")
            assert res_groups.status_code == 200
            groups = res_groups.json()
            assert len(groups) >= 4
            group_dict = {g["id"]: g for g in groups}
            assert group_dict["linux_baseline"]["name"] == "Linux 基线"
            assert group_dict["network_baseline"]["name"] == "网络基线"
            assert group_dict["lethal_defense"]["name"] == "高危拦截"
            assert group_dict["readonly_inspection"]["name"] == "只读巡检"

            # 2. POST /api/v1/rules/groups with built-in ID -> 409
            res_coll = await client.post(
                "/api/v1/rules/groups",
                json={
                    "id": "linux_baseline",
                    "name": "Collision Group",
                    "description": "Test collision",
                },
            )
            assert res_coll.status_code == 409

            # 3. POST /api/v1/rules/groups -> create custom group
            res_create = await client.post(
                "/api/v1/rules/groups",
                json={
                    "id": "custom_sec_group",
                    "name": "DMZ 隔离组",
                    "description": "DMZ 隔离区专用规则组",
                    "target_category": "server",
                    "rule_ids": ["CMD-LNX-001", "CMD-LNX-002"],
                },
            )
            assert res_create.status_code == 201
            created_grp = res_create.json()
            assert created_grp["id"] == "custom_sec_group"
            assert created_grp["is_builtin"] is False
            assert "CMD-LNX-001" in created_grp["rule_ids"]

            # 4. Duplicate ID -> 409
            res_dup = await client.post(
                "/api/v1/rules/groups",
                json={
                    "id": "custom_sec_group",
                    "name": "Duplicate Group",
                },
            )
            assert res_dup.status_code == 409

            # 5. GET /api/v1/rules/groups contains the custom group
            res_after = await client.get("/api/v1/rules/groups")
            assert res_after.status_code == 200
            all_ids = [g["id"] for g in res_after.json()]
            assert "custom_sec_group" in all_ids

            # 6. Create device assigned to custom_sec_group
            async with session_factory() as session:
                dev = DeviceAsset(
                    name="dmz-nginx-01",
                    category="server",
                    platform="linux",
                    ip_address="192.168.10.5",
                    port=22,
                    credential_ref="vault/dmz01",
                    status="online",
                    extra_metadata={
                        "rule_groups": ["linux_baseline", "custom_sec_group"],
                    },
                )
                session.add(dev)
                await session.commit()
                await session.refresh(dev)
                dev_id = dev.id

            # 7. DELETE built-in group -> 400 Bad Request
            res_del_builtin = await client.delete("/api/v1/rules/groups/linux_baseline")
            assert res_del_builtin.status_code == 400

            # 8. DELETE custom rule group -> 204 No Content
            res_del = await client.delete("/api/v1/rules/groups/custom_sec_group")
            assert res_del.status_code == 204

            # 9. Verify group removed from list
            res_final = await client.get("/api/v1/rules/groups")
            final_ids = [g["id"] for g in res_final.json()]
            assert "custom_sec_group" not in final_ids

            # 10. Verify device extra_metadata had custom_sec_group automatically unbound
            async with session_factory() as session:
                refreshed_dev = await session.get(DeviceAsset, dev_id)
                assert refreshed_dev is not None
                assigned_groups = refreshed_dev.extra_metadata.get("rule_groups", [])
                assert "custom_sec_group" not in assigned_groups
                assert "linux_baseline" in assigned_groups

        app.dependency_overrides.clear()


    @pytest.mark.asyncio
    async def test_rule_creation_platform_mapping_and_id_validation(
        self,
        setup_test_db,
    ):
        """Test rule category resolution and rule group ID syntax validation."""
        engine, session_factory = setup_test_db

        async def override_get_db():
            async with session_factory() as session:
                try:
                    yield session
                    await session.commit()
                except Exception:
                    await session.rollback()

        app.dependency_overrides[get_db_session] = override_get_db

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # 1. Invalid ID with slashes should fail schema validation (422)
            res_invalid = await client.post(
                "/api/v1/rules/groups",
                json={
                    "id": "invalid/group/id",
                    "name": "Invalid Group",
                },
            )
            assert res_invalid.status_code == 422

            # 2. Create rule with platform="linux" -> target_category resolves to "server"
            res_rule = await client.post(
                "/api/v1/rules",
                json={
                    "rule_id": "CMD-TEST-MAP-001",
                    "name": "Test Platform Mapping",
                    "category": "command",
                    "platform": "linux",
                    "pattern": r"^dangerous_cmd\b",
                    "action": "BLOCK",
                    "risk_level": "CRITICAL",
                    "description": "Rule to test platform to category mapping",
                    "enabled": True,
                },
            )
            assert res_rule.status_code == 201
            async with session_factory() as session:
                stmt = select(SecurityRule).where(SecurityRule.rule_id == "CMD-TEST-MAP-001")
                db_rule = (await session.execute(stmt)).scalar_one_or_none()
                assert db_rule is not None
                assert db_rule.target_category == "server"
                assert "all" in db_rule.target_platforms or "linux-all" in db_rule.target_platforms

        app.dependency_overrides.clear()


