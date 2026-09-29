"""In-memory compiled rule registry with bucketed indexing and sub-millisecond evaluation."""

from __future__ import annotations

import re
import time
from collections.abc import Iterable
from typing import Any

from app.rules.models import (
    CompiledRule,
    RiskLevel,
    RuleLayer,
    RuleVerdict,
    VerdictAction,
)

# Severity priority ordering for sorting and conflict resolution
SEVERITY_ORDER: dict[RiskLevel, int] = {
    RiskLevel.CRITICAL: 5,
    RiskLevel.HIGH: 4,
    RiskLevel.MEDIUM: 3,
    RiskLevel.LOW: 2,
    RiskLevel.INFO: 1,
}

ACTION_STRICTNESS: dict[VerdictAction, int] = {
    VerdictAction.BLOCK: 5,
    VerdictAction.REJECT: 4,
    VerdictAction.REQUIRE_APPROVAL: 3,
    VerdictAction.WARN: 2,
    VerdictAction.ALLOW: 1,
}


def compile_pattern(pattern: str, pattern_type: str) -> re.Pattern[str] | None:
    """Pre-compile regex patterns with safe flags."""
    if pattern_type == "regex":
        return re.compile(pattern)
    elif pattern_type == "multiline_regex":
        return re.compile(pattern, re.MULTILINE | re.DOTALL)
    return None


class RuleRegistry:
    """Immutable compiled rule registry providing ultra-low latency evaluation (< 1ms)."""

    def __init__(self, rules: list[CompiledRule]):
        self._rules = {r.rule_id: r for r in rules if r.enabled}
        self._all_rules = list(self._rules.values())

        # Partition whitelist rules (action == ALLOW) for fast-pass
        self._whitelist_rules = [r for r in self._all_rules if r.action == VerdictAction.ALLOW]
        # Non-whitelist rules ordered by risk severity descending
        self._inspection_rules = sorted(
            [r for r in self._all_rules if r.action != VerdictAction.ALLOW],
            key=lambda r: (ACTION_STRICTNESS.get(r.action, 0), SEVERITY_ORDER.get(r.risk_level, 0)),
            reverse=True,
        )

        # Memoization cache for bucketed queries: (category, platform, env, layer)
        self._bucket_cache: dict[tuple[str, str, str, RuleLayer], list[CompiledRule]] = {}
        self._whitelist_bucket_cache: dict[tuple[str, str, str, RuleLayer], list[CompiledRule]] = {}

    @classmethod
    def from_rules(cls, raw_rules: Iterable[Any]) -> RuleRegistry:
        """Construct a compiled registry from database models or dictionaries."""
        compiled_list: list[CompiledRule] = []
        for raw in raw_rules:
            if isinstance(raw, CompiledRule):
                compiled_list.append(raw)
                continue

            # Extract fields whether from SQLAlchemy model or dict
            def _get_val(k: str, default: Any = None, _item: Any = raw) -> Any:
                if isinstance(_item, dict):
                    return _item.get(k, default)
                return getattr(_item, k, default)

            rule_id = _get_val("rule_id") or _get_val("id") or "UNKNOWN"
            layer_val = _get_val("layer", "command")
            layer = RuleLayer(layer_val) if isinstance(layer_val, str) else layer_val
            name = _get_val("name", "")
            target_category = _get_val("target_category", "all")
            target_platforms = _get_val("target_platforms") or ["all"]
            env_scope = _get_val("env_scope") or ["all"]
            pattern_type = _get_val("pattern_type", "regex")
            pattern = _get_val("pattern", "")
            action_val = _get_val("action", "REQUIRE_APPROVAL")
            action = VerdictAction(action_val) if isinstance(action_val, str) else action_val
            risk_val = _get_val("risk_level", "HIGH")
            risk_level = RiskLevel(risk_val) if isinstance(risk_val, str) else risk_val
            enabled = bool(_get_val("enabled", True))
            reason = _get_val("reason", "")

            compiled_re = compile_pattern(pattern, pattern_type)

            compiled_rule = CompiledRule(
                rule_id=str(rule_id),
                layer=layer,
                name=str(name),
                target_category=str(target_category),
                target_platforms=list(target_platforms),
                env_scope=list(env_scope),
                pattern_type=str(pattern_type),
                pattern=str(pattern),
                compiled_pattern=compiled_re,
                action=action,
                risk_level=risk_level,
                enabled=enabled,
                reason=str(reason),
            )
            compiled_list.append(compiled_rule)

        return cls(compiled_list)

    @property
    def total_rules(self) -> int:
        """Total number of enabled rules currently held in registry."""
        return len(self._rules)

    def _matches_bucket(
        self,
        rule: CompiledRule,
        category: str,
        platform: str,
        env: str,
        layer: RuleLayer,
    ) -> bool:
        """Check if a rule is applicable to target asset category, platform, env, and layer."""
        if rule.layer != layer:
            return False

        # Category check
        if rule.target_category not in ("all", category):
            return False

        # Env scope check
        if "all" not in rule.env_scope and env not in rule.env_scope:
            return False

        # Platform check
        plat_lower = platform.lower()
        rule_plats = [p.lower() for p in rule.target_platforms]
        if "all" in rule_plats or f"{category}-all" in rule_plats:
            return True
        if plat_lower in rule_plats:
            return True

        # Check Linux platform umbrella
        linux_umbrella = {"linux", "linux-all", "server-all"}
        linux_distros = {
            "linux",
            "ubuntu",
            "debian",
            "centos",
            "rhel",
            "openeuler",
            "rocky",
            "alma",
            "server",
            "host",
        }
        if any(lp in rule_plats for lp in linux_umbrella) and (
            plat_lower in linux_distros or category == "server"
        ):
            return True

        # Check Network platform umbrella
        network_umbrella = {"network", "network-all"}
        network_types = {
            "cisco",
            "cisco_ios",
            "cisco_nxos",
            "huawei",
            "vrp",
            "h3c",
            "comware",
            "arista",
            "junos",
            "juniper",
        }
        if any(np in rule_plats for np in network_umbrella) and (
            plat_lower in network_types or category == "network"
        ):
            return True

        # Partial vendor keyword matching (e.g. 'cisco_ios' matches 'cisco')
        for rp in rule_plats:
            if rp in plat_lower or plat_lower in rp:
                return True

        return False

    def get_whitelist_rules(
        self,
        category: str,
        platform: str,
        env: str,
        layer: RuleLayer = RuleLayer.COMMAND,
    ) -> list[CompiledRule]:
        """Fetch applicable whitelist rules for quick pass."""
        cache_key = (category.lower(), platform.lower(), env.lower(), layer)
        if cache_key in self._whitelist_bucket_cache:
            return self._whitelist_bucket_cache[cache_key]

        bucket = [
            r
            for r in self._whitelist_rules
            if self._matches_bucket(r, category, platform, env, layer)
        ]
        self._whitelist_bucket_cache[cache_key] = bucket
        return bucket

    def get_inspection_rules(
        self,
        category: str,
        platform: str,
        env: str,
        layer: RuleLayer = RuleLayer.COMMAND,
    ) -> list[CompiledRule]:
        """Fetch applicable inspection rules (BLOCK / APPROVAL / WARN)."""
        cache_key = (category.lower(), platform.lower(), env.lower(), layer)
        if cache_key in self._bucket_cache:
            return self._bucket_cache[cache_key]

        bucket = [
            r
            for r in self._inspection_rules
            if self._matches_bucket(r, category, platform, env, layer)
        ]
        self._bucket_cache[cache_key] = bucket
        return bucket

    def evaluate(
        self,
        command: str,
        category: str = "server",
        platform: str = "linux",
        env: str = "all",
        layer: RuleLayer = RuleLayer.COMMAND,
    ) -> RuleVerdict | None:
        """Evaluate a command against applicable rules with microsecond latency.

        Returns:
            RuleVerdict if any matching rule was found, otherwise None.
        """
        start_time = time.perf_counter()

        # Step 1: Whitelist Fast-Pass
        whitelist = self.get_whitelist_rules(category, platform, env, layer)
        for rule in whitelist:
            if rule.matches(command):
                dur_us = (time.perf_counter() - start_time) * 1_000_000
                return RuleVerdict(
                    action=VerdictAction.ALLOW,
                    matched_rule_id=rule.rule_id,
                    matched_rule_name=rule.name,
                    risk_level=rule.risk_level,
                    reason=rule.reason or "Command matched safe whitelist",
                    duration_us=round(dur_us, 2),
                    command=command,
                )

        # Step 2: Risk and Interception Pattern Matching
        candidates = self.get_inspection_rules(category, platform, env, layer)
        matched_rules: list[CompiledRule] = []

        for rule in candidates:
            if rule.matches(command):
                matched_rules.append(rule)
                # If we encounter a critical block rule, we can break early as it's the highest severity
                if rule.action == VerdictAction.BLOCK and rule.risk_level == RiskLevel.CRITICAL:
                    break

        if not matched_rules:
            return None

        # Step 3: Conflict Resolution (Most Restrictive Action Wins)
        # Sort matched rules by action strictness descending, then severity descending
        selected_rule = max(
            matched_rules,
            key=lambda r: (ACTION_STRICTNESS.get(r.action, 0), SEVERITY_ORDER.get(r.risk_level, 0)),
        )

        dur_us = (time.perf_counter() - start_time) * 1_000_000
        return RuleVerdict(
            action=selected_rule.action,
            matched_rule_id=selected_rule.rule_id,
            matched_rule_name=selected_rule.name,
            risk_level=selected_rule.risk_level,
            reason=selected_rule.reason,
            duration_us=round(dur_us, 2),
            command=command,
        )
