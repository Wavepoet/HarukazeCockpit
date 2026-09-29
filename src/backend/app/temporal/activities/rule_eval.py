"""Temporal Activity: RuleEngine pre-flight security evaluation."""

from __future__ import annotations

import logging

from temporalio import activity

from app.db.session import AsyncSessionLocal
from app.models.device import DeviceAsset
from app.rules.engine import RuleEngine
from app.rules.models import RiskLevel, VerdictAction
from app.rules.registry import RuleRegistry
from app.rules.sync import find_project_rules_dir
from app.rules.yaml_store import load_rules_from_directory
from app.temporal.schemas import RuleEvalActivityInput, RuleEvalActivityResult

logger = logging.getLogger(__name__)

# Risk priority ordering for highest risk resolution
RISK_ORDER = {
    RiskLevel.INFO: 0,
    RiskLevel.LOW: 1,
    RiskLevel.MEDIUM: 2,
    RiskLevel.HIGH: 3,
    RiskLevel.CRITICAL: 4,
}


@activity.defn(name="evaluate_change_rules")
async def evaluate_change_rules(params: RuleEvalActivityInput) -> RuleEvalActivityResult:
    """Perform pre-flight evaluation of change commands against security rules."""
    logger.info(
        "Evaluating %d command(s) for device_id=%d, operator=%s",
        len(params.commands),
        params.device_id,
        params.operator,
    )

    async with AsyncSessionLocal() as session:
        device = await session.get(DeviceAsset, params.device_id)

    # Initialize RuleEngine with compiled rules from disk
    try:
        rules_dir = find_project_rules_dir()
        rules = load_rules_from_directory(rules_dir)
        engine = RuleEngine(registry=RuleRegistry(rules))
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to load rules from directory: %s; using default RuleEngine", exc)
        engine = RuleEngine()

    highest_risk = RiskLevel.INFO
    matched_rules: list[str] = []
    audit_reasons: list[str] = []
    has_approval = False
    has_block = False

    for cmd in params.commands:
        verdict = engine.evaluate_command(command=cmd, device=device)

        if RISK_ORDER.get(verdict.risk_level, 0) > RISK_ORDER.get(highest_risk, 0):
            highest_risk = verdict.risk_level

        if verdict.matched_rule_id:
            matched_rules.append(verdict.matched_rule_id)
        if verdict.reason:
            audit_reasons.append(f"[{cmd}]: {verdict.reason}")

        if verdict.action in (VerdictAction.BLOCK, VerdictAction.REJECT):
            has_block = True
        elif verdict.action == VerdictAction.REQUIRE_APPROVAL:
            has_approval = True

    final_verdict = "PASSED"
    if has_block:
        final_verdict = "BLOCKED"
    elif has_approval:
        final_verdict = "REQUIRE_APPROVAL"

    return RuleEvalActivityResult(
        verdict=final_verdict,
        risk_level=highest_risk.value if hasattr(highest_risk, "value") else str(highest_risk),
        matched_rules=matched_rules,
        audit_reasons=audit_reasons,
    )
