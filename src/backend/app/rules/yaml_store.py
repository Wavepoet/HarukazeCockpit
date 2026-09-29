"""YAML file parser, serializer, and disk storage loader for security rules."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

import yaml


def _normalize_rule_dict(
    raw: dict[str, Any], default_layer: str = "command", default_category: str = "all"
) -> dict[str, Any]:
    """Normalize rule dictionary fields to match SecurityRule schema."""
    rule_id = raw.get("rule_id") or raw.get("id") or "UNKNOWN"
    layer = raw.get("layer") or default_layer
    name = raw.get("name") or str(rule_id)
    target_category = raw.get("target_category") or default_category
    target_platforms = raw.get("target_platforms") or ["all"]
    env_scope = raw.get("env_scope") or ["all"]
    pattern_type = raw.get("pattern_type") or "regex"
    pattern = raw.get("pattern") or ""
    action = raw.get("action") or "REQUIRE_APPROVAL"
    risk_level = raw.get("risk_level") or "HIGH"
    enabled = raw.get("enabled", True)
    reason = raw.get("reason") or ""

    return {
        "rule_id": str(rule_id),
        "layer": str(layer).lower(),
        "name": str(name),
        "target_category": str(target_category).lower(),
        "target_platforms": list(target_platforms),
        "env_scope": list(env_scope),
        "pattern_type": str(pattern_type).lower(),
        "pattern": str(pattern),
        "action": str(action).upper(),
        "risk_level": str(risk_level).upper(),
        "enabled": bool(enabled),
        "reason": str(reason),
    }


def load_rules_from_yaml_file(file_path: str | Path) -> list[dict[str, Any]]:
    """Load and normalize security rules from a single YAML file."""
    path = Path(file_path)
    if not path.is_file():
        return []

    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if not data:
        return []

    rules_list: list[dict[str, Any]] = []
    default_layer = "command"
    default_category = "all"

    if isinstance(data, dict):
        default_layer = data.get("layer", "command")
        default_category = data.get("category") or data.get("target_category", "all")
        raw_items = data.get("rules", [])
        if isinstance(raw_items, list):
            for item in raw_items:
                if isinstance(item, dict):
                    rules_list.append(_normalize_rule_dict(item, default_layer, default_category))
    elif isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                rules_list.append(_normalize_rule_dict(item, default_layer, default_category))

    return rules_list


def load_rules_from_directory(dir_path: str | Path) -> list[dict[str, Any]]:
    """Recursively discover and load all rules from a directory of YAML files."""
    root = Path(dir_path)
    if not root.is_dir():
        return []

    collected: list[dict[str, Any]] = []
    for ext in ("*.yaml", "*.yml"):
        for file in sorted(root.rglob(ext)):
            # Infer default layer by parent directory name if applicable
            parent_name = file.parent.name.lower()
            default_layer = "code" if "code" in parent_name else "command"
            rules = load_rules_from_yaml_file(file)
            for r in rules:
                if not r.get("layer"):
                    r["layer"] = default_layer
            collected.extend(rules)

    return collected


def dump_rules_to_yaml_file(
    rules: Iterable[Any],
    output_path: str | Path,
    header_comment: str | None = None,
) -> None:
    """Serialize a collection of rules into clean, human-readable YAML on disk."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    items: list[dict[str, Any]] = []
    for r in rules:
        if isinstance(r, dict):
            rule_dict = _normalize_rule_dict(r)
        else:
            # SQLAlchemy model or dataclass
            rule_dict = {
                "rule_id": getattr(r, "rule_id", None) or getattr(r, "id", "UNKNOWN"),
                "layer": str(getattr(r, "layer", "command")),
                "name": str(getattr(r, "name", "")),
                "target_category": str(getattr(r, "target_category", "all")),
                "target_platforms": list(getattr(r, "target_platforms", ["all"])),
                "env_scope": list(getattr(r, "env_scope", ["all"])),
                "pattern_type": str(getattr(r, "pattern_type", "regex")),
                "pattern": str(getattr(r, "pattern", "")),
                "action": str(getattr(r, "action", "REQUIRE_APPROVAL")),
                "risk_level": str(getattr(r, "risk_level", "HIGH")),
                "enabled": bool(getattr(r, "enabled", True)),
                "reason": str(getattr(r, "reason", "")),
            }
        items.append(rule_dict)

    data = {"rules": items}

    yaml_str = yaml.dump(
        data,
        default_flow_style=False,
        sort_keys=False,
        allow_unicode=True,
    )

    with open(path, "w", encoding="utf-8") as f:
        if header_comment:
            f.write(f"# {header_comment.strip()}\n\n")
        f.write(yaml_str)
