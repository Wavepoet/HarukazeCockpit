"""Dry-run offline rule evaluation and simulation service."""

from __future__ import annotations

import time
from typing import Any

from pydantic import BaseModel, Field

from app.rules.engine import RuleEngine
from app.rules.models import RuleLayer, RuleVerdict, VerdictAction
from app.rules.registry import RuleRegistry


class DryRunRequest(BaseModel):
    """Payload for dry-run simulation testing."""

    command: str
    category: str = "server"
    platform: str = "linux"
    env: str = "all"
    layer: str = "command"
    draft_rules: list[dict[str, Any]] | None = Field(
        default=None,
        description="Optional temporary rules to evaluate against without affecting production registry",
    )


class DryRunResult(BaseModel):
    """Detailed simulation feedback for rule evaluation."""

    action: VerdictAction
    command: str
    matched_rule_id: str | None = None
    matched_rule_name: str | None = None
    risk_level: str = "INFO"
    reason: str = ""
    pattern: str | None = None
    duration_us: float = 0.0
    trace_summary: str = ""


class DryRunService:
    """Provides offline rule evaluation and testing bench."""

    def __init__(self, rule_engine: RuleEngine | None = None):
        self.rule_engine = rule_engine or RuleEngine()

    def simulate(self, request: DryRunRequest) -> DryRunResult:
        """Execute a simulated rule check against the active engine or ephemeral draft rules."""
        start_time = time.perf_counter()

        layer = RuleLayer.CODE if request.layer.lower() == "code" else RuleLayer.COMMAND

        if request.draft_rules:
            # Build ephemeral registry combining draft rules and active rules
            current_rules = list(self.rule_engine.registry._all_rules)
            draft_registry = RuleRegistry.from_rules(current_rules + request.draft_rules)
            verdict: RuleVerdict | None = draft_registry.evaluate(
                command=request.command,
                category=request.category.lower(),
                platform=request.platform.lower(),
                env=request.env.lower(),
                layer=layer,
            )
        else:
            verdict = self.rule_engine.registry.evaluate(
                command=request.command,
                category=request.category.lower(),
                platform=request.platform.lower(),
                env=request.env.lower(),
                layer=layer,
            )

        dur_us = (time.perf_counter() - start_time) * 1_000_000

        if verdict is not None:
            trace = (
                f"Matched [{verdict.action.value}] rule {verdict.matched_rule_id} "
                f"({verdict.matched_rule_name}): {verdict.reason}"
            )
            return DryRunResult(
                action=verdict.action,
                command=request.command,
                matched_rule_id=verdict.matched_rule_id,
                matched_rule_name=verdict.matched_rule_name,
                risk_level=verdict.risk_level.value,
                reason=verdict.reason,
                duration_us=round(dur_us, 2),
                trace_summary=trace,
            )

        # Fallback handling
        action = (
            VerdictAction.REQUIRE_APPROVAL if self.rule_engine.strict_mode else VerdictAction.ALLOW
        )
        trace = (
            "No matching rule found. Strict mode intercepted as REQUIRE_APPROVAL."
            if self.rule_engine.strict_mode
            else "No matching rule found. Permissive default allowed execution."
        )
        return DryRunResult(
            action=action,
            command=request.command,
            matched_rule_id=None,
            matched_rule_name=None,
            risk_level="INFO",
            reason=trace,
            duration_us=round(dur_us, 2),
            trace_summary=trace,
        )
