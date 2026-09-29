"""High-level RuleEngine coordinating fast matching, strict/permissive modes, and registry hot-swaps."""

from __future__ import annotations

import time
from typing import Any

from app.rules.models import (
    RiskLevel,
    RuleLayer,
    RuleVerdict,
    VerdictAction,
)
from app.rules.registry import RuleRegistry


class RuleEngine:
    """Security rule engine acting as the AI bastion host decision brain."""

    def __init__(
        self,
        registry: RuleRegistry | None = None,
        strict_mode: bool = False,
    ):
        self._registry = registry or RuleRegistry([])
        self.strict_mode = strict_mode

    @property
    def registry(self) -> RuleRegistry:
        """Get the current compiled rule registry."""
        return self._registry

    def set_registry(self, new_registry: RuleRegistry) -> None:
        """Atomically hot-swap the in-memory compiled rule registry."""
        self._registry = new_registry

    def evaluate_command(
        self,
        command: str,
        device: Any = None,
        category: str | None = None,
        platform: str | None = None,
        env: str | None = None,
    ) -> RuleVerdict:
        """Evaluate a single command before dispatching to a device.

        Extracts metadata from the `device` asset if provided, otherwise uses explicit parameters.
        Applies permissive default or strict mode when no rule matches.
        """
        start_time = time.perf_counter()

        # Resolve asset category, platform, and environment
        cat = category
        plat = platform
        environment = env or "all"

        if device is not None:
            if isinstance(device, dict):
                cat = cat or device.get("category", "server")
                plat = plat or device.get("platform", "linux")
                metadata = device.get("extra_metadata") or {}
                if isinstance(metadata, dict):
                    environment = env or metadata.get("env", "all")
            else:
                cat = cat or getattr(device, "category", "server")
                plat = plat or getattr(device, "platform", "linux")
                metadata = getattr(device, "extra_metadata", None) or {}
                if isinstance(metadata, dict):
                    environment = env or metadata.get("env", "all")

        final_cat = (cat or "server").lower()
        final_plat = (plat or "linux").lower()
        final_env = (environment or "all").lower()

        # Step 1: In-memory evaluation against active registry
        verdict = self._registry.evaluate(
            command=command,
            category=final_cat,
            platform=final_plat,
            env=final_env,
            layer=RuleLayer.COMMAND,
        )

        if verdict is not None:
            return verdict

        # Step 2: Unmatched fallback (Permissive vs Strict mode)
        dur_us = (time.perf_counter() - start_time) * 1_000_000

        if self.strict_mode:
            return RuleVerdict(
                action=VerdictAction.REQUIRE_APPROVAL,
                matched_rule_id=None,
                matched_rule_name=None,
                risk_level=RiskLevel.MEDIUM,
                reason="Strict mode enabled: Unrecognized non-whitelisted command requires approval",
                duration_us=round(dur_us, 2),
                command=command,
            )

        # Default Permissive Mode
        return RuleVerdict(
            action=VerdictAction.ALLOW,
            matched_rule_id=None,
            matched_rule_name=None,
            risk_level=RiskLevel.INFO,
            reason="Permissive default: Unmatched command allowed",
            duration_us=round(dur_us, 2),
            command=command,
        )

    def evaluate_code(
        self,
        code_text: str,
        category: str = "server",
        platform: str = "linux",
        env: str = "all",
    ) -> RuleVerdict:
        """Statically evaluate a script, playbook, or multi-line configuration text block."""
        start_time = time.perf_counter()

        verdict = self._registry.evaluate(
            command=code_text,
            category=category.lower(),
            platform=platform.lower(),
            env=env.lower(),
            layer=RuleLayer.CODE,
        )

        if verdict is not None:
            return verdict

        dur_us = (time.perf_counter() - start_time) * 1_000_000
        return RuleVerdict(
            action=VerdictAction.ALLOW,
            matched_rule_id=None,
            matched_rule_name=None,
            risk_level=RiskLevel.INFO,
            reason="Code audit passed baseline check",
            duration_us=round(dur_us, 2),
            command=code_text[:80] + ("..." if len(code_text) > 80 else ""),
        )
