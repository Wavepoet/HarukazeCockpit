"""High-level RuleEngine coordinating fast matching, strict/permissive modes, and registry hot-swaps."""

from __future__ import annotations

import time
from typing import Any

from app.rules.models import (
    BUILTIN_RULE_GROUPS,
    RiskLevel,
    RuleGroupInfo,
    RuleLayer,
    RuleVerdict,
    VerdictAction,
    get_builtin_rule_groups,
)
from app.rules.registry import RuleRegistry


_shared_engine: RuleEngine | None = None


def get_shared_engine() -> RuleEngine:
    """Retrieve the application-wide shared RuleEngine singleton instance."""
    global _shared_engine
    if _shared_engine is None:
        _shared_engine = RuleEngine()
    return _shared_engine


class RuleEngine:
    """Security rule engine acting as the AI bastion host decision brain."""

    def __init__(
        self,
        registry: RuleRegistry | None = None,
        strict_mode: bool = False,
    ):
        self._registry = registry or RuleRegistry([])
        self.strict_mode = strict_mode

    _custom_groups: dict[str, RuleGroupInfo] = {}

    @property
    def registry(self) -> RuleRegistry:
        """Get the current compiled rule registry."""
        return self._registry

    def set_registry(self, new_registry: RuleRegistry) -> None:
        """Atomically hot-swap the in-memory compiled rule registry."""
        self._registry = new_registry

    @classmethod
    def register_custom_group(cls, group: RuleGroupInfo) -> None:
        """Register or update an active custom rule group."""
        cls._custom_groups[group.id] = group

    @classmethod
    def unregister_custom_group(cls, group_id: str) -> None:
        """Remove a custom rule group from memory."""
        cls._custom_groups.pop(group_id, None)

    @classmethod
    def clear_custom_groups(cls) -> None:
        """Clear all loaded custom rule groups."""
        cls._custom_groups.clear()

    @classmethod
    def get_all_group_rule_ids(cls, group_ids: list[str]) -> set[str]:
        """Resolve all rule codes aggregated across the given group IDs."""
        rule_ids: set[str] = set()
        for gid in group_ids:
            if gid in BUILTIN_RULE_GROUPS:
                rule_ids.update(BUILTIN_RULE_GROUPS[gid].rule_ids)
            elif gid in cls._custom_groups:
                rule_ids.update(cls._custom_groups[gid].rule_ids)
        return rule_ids

    def get_rule_groups(self) -> list[RuleGroupInfo]:
        """Get all available built-in and registered custom rule groups."""
        return [*get_builtin_rule_groups(), *self._custom_groups.values()]

    def evaluate_command(
        self,
        command: str,
        device: Any = None,
        category: str | None = None,
        platform: str | None = None,
        env: str | None = None,
        rule_groups: list[str] | None = None,
        extra_rules: list[dict[str, Any]] | None = None,
    ) -> RuleVerdict:
        """Evaluate a single command before dispatching to a device.

        Extracts metadata from the `device` asset if provided, otherwise uses explicit parameters.
        Evaluates in order: Device Extra Rules > Device Assigned Groups > Global Baseline Rules > Fallback.
        """
        start_time = time.perf_counter()

        # Resolve asset category, platform, and environment
        cat = category
        plat = platform
        environment = env or "all"
        dev_extra_rules = extra_rules
        dev_rule_groups = rule_groups

        if device is not None:
            if isinstance(device, dict):
                cat = cat or device.get("category", "server")
                plat = plat or device.get("platform", "linux")
                metadata = device.get("extra_metadata") or {}
                if isinstance(metadata, dict):
                    environment = env or metadata.get("env", "all")
                    if dev_extra_rules is None:
                        dev_extra_rules = metadata.get("extra_rules")
                    if dev_rule_groups is None:
                        dev_rule_groups = metadata.get("rule_groups")
            else:
                cat = cat or getattr(device, "category", "server")
                plat = plat or getattr(device, "platform", "linux")
                metadata = getattr(device, "extra_metadata", None) or {}
                if isinstance(metadata, dict):
                    environment = env or metadata.get("env", "all")
                    if dev_extra_rules is None:
                        dev_extra_rules = metadata.get("extra_rules")
                    if dev_rule_groups is None:
                        dev_rule_groups = metadata.get("rule_groups")

        final_cat = (cat or "server").lower()
        final_plat = (plat or "linux").lower()
        final_env = (environment or "all").lower()

        # Step 1: Device Extra Rules
        if dev_extra_rules:
            extra_reg = RuleRegistry.from_rules(dev_extra_rules)
            verdict = extra_reg.evaluate(
                command=command,
                category=final_cat,
                platform=final_plat,
                env=final_env,
                layer=RuleLayer.COMMAND,
            )
            if verdict is not None:
                return verdict

        # Step 2: Device Bound Rule Groups
        if dev_rule_groups:
            group_rule_ids = self.get_all_group_rule_ids(dev_rule_groups)

            if group_rule_ids:
                bound_rules = [r for r in self._registry._all_rules if r.rule_id in group_rule_ids]
                if bound_rules:
                    group_reg = RuleRegistry(bound_rules)
                    verdict = group_reg.evaluate(
                        command=command,
                        category=final_cat,
                        platform=final_plat,
                        env=final_env,
                        layer=RuleLayer.COMMAND,
                    )
                    if verdict is not None:
                        return verdict

        # Step 3: Global Baseline Rules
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
