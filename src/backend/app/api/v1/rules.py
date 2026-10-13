"""Security rules management, synchronization, and dry-run sandbox API controller."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.models.device import DeviceAsset
from app.models.security_rule import SecurityRule, SecurityRuleGroup
from app.rules.dry_run import DryRunRequest as RuleDryRunRequest
from app.rules.dry_run import DryRunService
from app.rules.engine import RuleEngine, get_shared_engine
from app.rules.models import BUILTIN_RULE_GROUPS, RuleGroupInfo, get_builtin_rule_groups
from app.rules.sync import RuleSyncService
from app.schemas.rule import (
    DryRunRequest,
    DryRunResponse,
    RuleGroupCreateRequest,
    RuleGroupResponse,
    SecurityRuleCreateRequest,
    SecurityRulePageResponse,
    SecurityRuleResponse,
    SecurityRuleUpdateRequest,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/rules", tags=["rules"])


def _resolve_category_and_platforms(platform: str) -> tuple[str, list[str]]:
    """Map platform string to asset target_category and target_platforms array."""
    plat = (platform or "all").lower().strip()
    if plat in ("linux", "ubuntu", "debian", "centos", "rhel", "server"):
        return "server", ["linux-all", plat] if plat not in ("linux", "server") else ["all"]
    elif plat in ("network", "cisco_ios", "huawei_vrp", "arista_eos"):
        return "network", [plat] if plat != "network" else ["all"]
    return "all", ["all"]


def get_rule_sync_service() -> RuleSyncService:
    """Dependency injector for RuleSyncService."""
    return RuleSyncService()


def get_dry_run_service() -> DryRunService:
    """Dependency injector for DryRunService initialized with shared engine."""
    return DryRunService(rule_engine=get_shared_engine())


@router.get(
    "",
    response_model=SecurityRulePageResponse,
    status_code=status.HTTP_200_OK,
    summary="List paginated security rules",
)
async def list_rules(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    category: Annotated[str | None, Query(description="Filter by category ('command' or 'code')")] = None,
    rule_action: Annotated[str | None, Query(alias="action", description="Filter by action")] = None,
    risk_level: Annotated[str | None, Query(description="Filter by risk level")] = None,
    enabled: Annotated[bool | None, Query(description="Filter by enabled status")] = None,
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    limit: Annotated[int, Query(ge=1, le=100, description="Page limit")] = 50,
) -> SecurityRulePageResponse:
    """List security rules with optional category, action, and risk filtering."""
    stmt = select(SecurityRule)
    count_stmt = select(func.count()).select_from(SecurityRule)

    if category is not None:
        stmt = stmt.where(SecurityRule.layer == category)
        count_stmt = count_stmt.where(SecurityRule.layer == category)
    if rule_action is not None:
        stmt = stmt.where(SecurityRule.action == rule_action)
        count_stmt = count_stmt.where(SecurityRule.action == rule_action)
    if risk_level is not None:
        stmt = stmt.where(SecurityRule.risk_level == risk_level)
        count_stmt = count_stmt.where(SecurityRule.risk_level == risk_level)
    if enabled is not None:
        stmt = stmt.where(SecurityRule.enabled == enabled)
        count_stmt = count_stmt.where(SecurityRule.enabled == enabled)

    total_res = await session.execute(count_stmt)
    total = total_res.scalar_one()

    offset = max(0, (page - 1) * limit)
    stmt = stmt.order_by(SecurityRule.created_at.desc()).offset(offset).limit(limit)

    items_res = await session.execute(stmt)
    items = list(items_res.scalars().all())

    return SecurityRulePageResponse(
        total=total,
        items=[
            SecurityRuleResponse(
                id=r.id,
                rule_id=r.rule_id,
                name=r.name,
                category=r.layer,
                platform=r.target_category,
                pattern=r.pattern,
                action=r.action,
                risk_level=r.risk_level,
                description=r.reason,
                enabled=r.enabled,
                created_at=r.created_at,
                updated_at=r.updated_at,
            )
            for r in items
        ],
        page=page,
        limit=limit,
    )


@router.post(
    "",
    response_model=SecurityRuleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new security rule",
)
async def create_rule(
    payload: SecurityRuleCreateRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    sync_service: Annotated[RuleSyncService, Depends(get_rule_sync_service)],
) -> SecurityRuleResponse:
    """Create a new security rule and refresh the in-memory rule engine."""
    stmt = select(SecurityRule).where(SecurityRule.rule_id == payload.rule_id)
    existing = await session.execute(stmt)
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Security rule '{payload.rule_id}' already exists",
        )

    cat, plats = _resolve_category_and_platforms(payload.platform)
    rule = SecurityRule(
        rule_id=payload.rule_id,
        name=payload.name,
        layer=payload.category,
        target_category=cat,
        target_platforms=plats,
        pattern=payload.pattern,
        action=payload.action,
        risk_level=payload.risk_level,
        reason=payload.description,
        enabled=payload.enabled,
    )
    session.add(rule)
    await session.commit()
    await session.refresh(rule)

    # Refresh in-memory rule engine
    try:
        await sync_service.refresh_engine_from_db(session, get_shared_engine())
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not hot-reload rule engine: %s", exc)


    return SecurityRuleResponse(
        id=rule.id,
        rule_id=rule.rule_id,
        name=rule.name,
        category=rule.layer,
        platform=rule.target_category,
        pattern=rule.pattern,
        action=rule.action,
        risk_level=rule.risk_level,
        description=rule.reason,
        enabled=rule.enabled,
        created_at=rule.created_at,
        updated_at=rule.updated_at,
    )


@router.get(
    "/groups",
    response_model=list[RuleGroupResponse],
    status_code=status.HTTP_200_OK,
    summary="List available rule groups and their assigned rule IDs",
)
async def list_rule_groups(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[RuleGroupResponse]:
    """Retrieve all available built-in and database-persisted security rule groups."""
    groups: list[RuleGroupResponse] = [
        RuleGroupResponse(
            id=g.id,
            name=g.name,
            description=g.description,
            target_category=g.target_category,
            is_builtin=g.is_builtin,
            rule_ids=g.rule_ids,
        )
        for g in get_builtin_rule_groups()
    ]

    stmt = select(SecurityRuleGroup).order_by(SecurityRuleGroup.created_at.asc())
    result = await session.execute(stmt)
    db_groups = result.scalars().all()

    for dg in db_groups:
        groups.append(
            RuleGroupResponse(
                id=dg.group_id,
                name=dg.name,
                description=dg.description,
                target_category=dg.target_category,
                is_builtin=dg.is_builtin,
                rule_ids=dg.rule_ids or [],
            )
        )

    return groups


@router.post(
    "/groups",
    response_model=RuleGroupResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a custom security rule group",
)
async def create_rule_group(
    payload: RuleGroupCreateRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> RuleGroupResponse:
    """Create a new custom rule group in database."""
    target_id = (payload.group_id or payload.id or "").strip()
    if not target_id:
        import uuid

        target_id = f"custom_group_{uuid.uuid4().hex[:8]}"

    if target_id in BUILTIN_RULE_GROUPS:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Rule group '{target_id}' collides with a built-in rule group",
        )

    stmt = select(SecurityRuleGroup).where(SecurityRuleGroup.group_id == target_id)
    existing = await session.execute(stmt)
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Rule group '{target_id}' already exists",
        )

    rule_group = SecurityRuleGroup(
        group_id=target_id,
        name=payload.name,
        description=payload.description,
        target_category=payload.target_category,
        is_builtin=False,
        rule_ids=list(payload.rule_ids or []),
    )
    session.add(rule_group)
    await session.commit()
    await session.refresh(rule_group)

    RuleEngine.register_custom_group(
        RuleGroupInfo(
            id=rule_group.group_id,
            name=rule_group.name,
            description=rule_group.description,
            target_category=rule_group.target_category,
            is_builtin=False,
            rule_ids=rule_group.rule_ids,
        )
    )

    return RuleGroupResponse(
        id=rule_group.group_id,
        name=rule_group.name,
        description=rule_group.description,
        target_category=rule_group.target_category,
        is_builtin=rule_group.is_builtin,
        rule_ids=rule_group.rule_ids,
    )


@router.delete(
    "/groups/{group_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a custom security rule group",
)
async def delete_rule_group(
    group_id: str,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    """Delete a custom rule group and unbind it from any associated devices."""
    if group_id in BUILTIN_RULE_GROUPS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Built-in rule group '{group_id}' cannot be deleted",
        )

    stmt = select(SecurityRuleGroup).where(SecurityRuleGroup.group_id == group_id)
    res = await session.execute(stmt)
    db_group = res.scalar_one_or_none()

    if not db_group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rule group '{group_id}' not found",
        )

    await session.delete(db_group)

    # Automatically unbind this rule group from all devices
    dev_stmt = select(DeviceAsset)
    dev_res = await session.execute(dev_stmt)
    devices = dev_res.scalars().all()
    for dev in devices:
        meta = dev.extra_metadata or {}
        if isinstance(meta, dict) and "rule_groups" in meta:
            assigned = meta.get("rule_groups")
            if isinstance(assigned, list) and group_id in assigned:
                new_assigned = [gid for gid in assigned if gid != group_id]
                updated_meta = dict(meta)
                updated_meta["rule_groups"] = new_assigned
                dev.extra_metadata = updated_meta
                session.add(dev)

    await session.commit()
    RuleEngine.unregister_custom_group(group_id)


@router.get(
    "/{rule_id}",
    response_model=SecurityRuleResponse,
    status_code=status.HTTP_200_OK,
    summary="Get single security rule by rule_id or ID",
)
async def get_rule(
    rule_id: str,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> SecurityRuleResponse:
    """Retrieve security rule details by rule_id or integer ID."""
    if rule_id.isdigit():
        rule = await session.get(SecurityRule, int(rule_id))
    else:
        stmt = select(SecurityRule).where(SecurityRule.rule_id == rule_id)
        res = await session.execute(stmt)
        rule = res.scalar_one_or_none()

    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Rule '{rule_id}' not found")

    return SecurityRuleResponse(
        id=rule.id,
        rule_id=rule.rule_id,
        name=rule.name,
        category=rule.layer,
        platform=rule.target_category,
        pattern=rule.pattern,
        action=rule.action,
        risk_level=rule.risk_level,
        description=rule.reason,
        enabled=rule.enabled,
        created_at=rule.created_at,
        updated_at=rule.updated_at,
    )


@router.put(
    "/{rule_id}",
    response_model=SecurityRuleResponse,
    status_code=status.HTTP_200_OK,
    summary="Update an existing security rule",
)
async def update_rule(
    rule_id: str,
    payload: SecurityRuleUpdateRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    sync_service: Annotated[RuleSyncService, Depends(get_rule_sync_service)],
) -> SecurityRuleResponse:
    """Modify security rule configuration and update in-memory registry."""
    if rule_id.isdigit():
        rule = await session.get(SecurityRule, int(rule_id))
    else:
        stmt = select(SecurityRule).where(SecurityRule.rule_id == rule_id)
        res = await session.execute(stmt)
        rule = res.scalar_one_or_none()

    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Rule '{rule_id}' not found")

    if payload.name is not None:
        rule.name = payload.name
    if payload.category is not None:
        rule.layer = payload.category
    if payload.platform is not None:
        cat, plats = _resolve_category_and_platforms(payload.platform)
        rule.target_category = cat
        rule.target_platforms = plats
    if payload.pattern is not None:
        rule.pattern = payload.pattern
    if payload.action is not None:
        rule.action = payload.action
    if payload.risk_level is not None:
        rule.risk_level = payload.risk_level
    if payload.description is not None:
        rule.reason = payload.description
    if payload.enabled is not None:
        rule.enabled = payload.enabled

    await session.commit()
    await session.refresh(rule)

    # Refresh in-memory rule engine
    try:
        await sync_service.refresh_engine_from_db(session, get_shared_engine())
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not hot-reload rule engine: %s", exc)

    return SecurityRuleResponse(
        id=rule.id,
        rule_id=rule.rule_id,
        name=rule.name,
        category=rule.layer,
        platform=rule.target_category,
        pattern=rule.pattern,
        action=rule.action,
        risk_level=rule.risk_level,
        description=rule.reason,
        enabled=rule.enabled,
        created_at=rule.created_at,
        updated_at=rule.updated_at,
    )


@router.delete(
    "/{rule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a security rule",
)
async def delete_rule(
    rule_id: str,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    sync_service: Annotated[RuleSyncService, Depends(get_rule_sync_service)],
) -> None:
    """Delete a security rule and refresh the rule engine."""
    if rule_id.isdigit():
        rule = await session.get(SecurityRule, int(rule_id))
    else:
        stmt = select(SecurityRule).where(SecurityRule.rule_id == rule_id)
        res = await session.execute(stmt)
        rule = res.scalar_one_or_none()

    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Rule '{rule_id}' not found")

    await session.delete(rule)
    await session.commit()

    # Refresh in-memory rule engine
    try:
        await sync_service.refresh_engine_from_db(session, get_shared_engine())
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not hot-reload rule engine: %s", exc)



@router.post(
    "/sync",
    status_code=status.HTTP_200_OK,
    summary="Trigger bi-directional rule synchronization between DB and YAML",
)
async def sync_rules(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    sync_service: Annotated[RuleSyncService, Depends(get_rule_sync_service)],
    direction: Annotated[str, Query(description="'yaml_to_db' or 'db_to_yaml'")] = "yaml_to_db",
) -> dict[str, object]:
    """Synchronize rules between database store and disk YAML store."""
    if direction == "db_to_yaml":
        count = await sync_service.export_rules_to_yaml(session)
        return {"status": "success", "direction": direction, "exported_rules_count": count}

    inserted, skipped = await sync_service.seed_rules_from_yaml(session, overwrite=False)
    await sync_service.refresh_engine_from_db(session, get_shared_engine())
    return {
        "status": "success",
        "direction": "yaml_to_db",
        "inserted_or_updated": inserted,
        "skipped": skipped,
    }


@router.post(
    "/dry-run",
    response_model=DryRunResponse,
    status_code=status.HTTP_200_OK,
    summary="Execute zero-side-effect command dry-run evaluation",
)
async def dry_run_rules(
    payload: DryRunRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    dry_run_service: Annotated[DryRunService, Depends(get_dry_run_service)],
) -> DryRunResponse:
    """Simulate command execution against the rule engine without dispatching to any device."""
    platform = "linux"
    category = "server"
    assigned_groups = payload.rule_groups
    extra_rules = payload.extra_rules

    if payload.device_id is not None:
        device = await session.get(DeviceAsset, payload.device_id)
        if device:
            platform = device.platform
            category = device.category
            extra_meta = device.extra_metadata or {}
            if isinstance(extra_meta, dict):
                if assigned_groups is None:
                    assigned_groups = extra_meta.get("rule_groups")
                if extra_rules is None:
                    extra_rules = extra_meta.get("extra_rules")

    overall_verdict = "ALLOW"
    highest_risk = "INFO"
    matched_rules: list[str] = []
    audit_reasons: list[str] = []
    details: list[dict[str, object]] = []

    risk_ranking = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}

    for cmd in payload.commands:
        sim_req = RuleDryRunRequest(
            command=cmd,
            category=category,
            platform=platform,
            layer=payload.category,
            rule_groups=assigned_groups if isinstance(assigned_groups, list) else None,
            extra_rules=extra_rules if isinstance(extra_rules, list) else None,
        )
        sim_res = dry_run_service.simulate(sim_req)

        action_str = sim_res.action.value if hasattr(sim_res.action, "value") else str(sim_res.action)
        risk_str = sim_res.risk_level.upper()

        if action_str == "BLOCK":
            overall_verdict = "BLOCK"
        elif action_str == "REQUIRE_APPROVAL" and overall_verdict != "BLOCK":
            overall_verdict = "REQUIRE_APPROVAL"

        if risk_ranking.get(risk_str, 0) > risk_ranking.get(highest_risk, 0):
            highest_risk = risk_str

        if sim_res.matched_rule_id:
            matched_rules.append(sim_res.matched_rule_id)
        if sim_res.reason:
            audit_reasons.append(sim_res.reason)

        details.append({
            "command": cmd,
            "action": action_str,
            "risk_level": risk_str,
            "matched_rule_id": sim_res.matched_rule_id,
            "matched_rule_name": sim_res.matched_rule_name,
            "reason": sim_res.reason,
            "duration_us": sim_res.duration_us,
        })

    return DryRunResponse(
        verdict=overall_verdict,
        risk_level=highest_risk,
        matched_rules=list(dict.fromkeys(matched_rules)),
        audit_reasons=list(dict.fromkeys(audit_reasons)),
        evaluated_count=len(payload.commands),
        details=details,
    )
