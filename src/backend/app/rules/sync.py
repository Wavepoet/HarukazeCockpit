"""Synchronization service between PostgreSQL security_rules and disk YAML files."""

from __future__ import annotations

import logging
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.security_rule import SecurityRule
from app.rules.engine import RuleEngine
from app.rules.registry import RuleRegistry
from app.rules.yaml_store import dump_rules_to_yaml_file, load_rules_from_directory

logger = logging.getLogger(__name__)


def find_project_rules_dir() -> Path:
    """Find the default `rules/` directory across local workspace and container roots."""
    current = Path(__file__).resolve().parent
    for parent in [current, *current.parents]:
        rules_dir = parent / "rules"
        if rules_dir.is_dir():
            return rules_dir
    fallback = Path.cwd() / "rules"
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


class RuleSyncService:
    """Orchestrates Web-first dual storage synchronization and in-memory registry hot-swaps."""

    def __init__(self, rules_dir: Path | str | None = None):
        self.rules_dir = Path(rules_dir) if rules_dir else find_project_rules_dir()

    async def seed_rules_from_yaml(
        self,
        session: AsyncSession,
        rules_dir: Path | str | None = None,
        overwrite: bool = False,
    ) -> tuple[int, int]:
        """Load YAML baseline rules and seed the database using 'insert-only, never overwrite' by default.

        Returns:
            Tuple of (inserted_count, skipped_count).
        """
        target_dir = Path(rules_dir) if rules_dir else self.rules_dir
        disk_rules = load_rules_from_directory(target_dir)
        if not disk_rules:
            logger.info("No YAML rules found under %s to seed", target_dir)
            return (0, 0)

        # Query existing rule_ids from PostgreSQL
        stmt = select(SecurityRule.rule_id)
        result = await session.execute(stmt)
        existing_ids = set(result.scalars().all())

        inserted = 0
        skipped = 0

        for r_data in disk_rules:
            r_id = r_data["rule_id"]
            if r_id in existing_ids:
                if overwrite:
                    # Explicit administrative overwrite
                    stmt_rule = select(SecurityRule).where(SecurityRule.rule_id == r_id)
                    res = await session.execute(stmt_rule)
                    existing_rule = res.scalar_one_or_none()
                    if existing_rule:
                        existing_rule.name = r_data["name"]
                        existing_rule.layer = r_data["layer"]
                        existing_rule.target_category = r_data["target_category"]
                        existing_rule.target_platforms = r_data["target_platforms"]
                        existing_rule.env_scope = r_data["env_scope"]
                        existing_rule.pattern_type = r_data["pattern_type"]
                        existing_rule.pattern = r_data["pattern"]
                        existing_rule.action = r_data["action"]
                        existing_rule.risk_level = r_data["risk_level"]
                        existing_rule.enabled = r_data["enabled"]
                        existing_rule.reason = r_data["reason"]
                        inserted += 1
                else:
                    # Web-first rule: preserve DB configuration
                    skipped += 1
            else:
                new_rule = SecurityRule(
                    rule_id=r_data["rule_id"],
                    layer=r_data["layer"],
                    name=r_data["name"],
                    target_category=r_data["target_category"],
                    target_platforms=r_data["target_platforms"],
                    env_scope=r_data["env_scope"],
                    pattern_type=r_data["pattern_type"],
                    pattern=r_data["pattern"],
                    action=r_data["action"],
                    risk_level=r_data["risk_level"],
                    enabled=r_data["enabled"],
                    reason=r_data["reason"],
                )
                session.add(new_rule)
                existing_ids.add(r_id)
                inserted += 1

        await session.commit()
        logger.info(
            "Rule seeding complete: %d inserted/updated, %d preserved/skipped", inserted, skipped
        )
        return (inserted, skipped)

    async def refresh_engine_from_db(
        self,
        session: AsyncSession,
        engine: RuleEngine,
    ) -> RuleRegistry:
        """Fetch all enabled rules from PostgreSQL and atomically update the engine's in-memory registry."""
        stmt = select(SecurityRule).where(SecurityRule.enabled.is_(True))
        result = await session.execute(stmt)
        rules = list(result.scalars().all())

        new_registry = RuleRegistry.from_rules(rules)
        engine.set_registry(new_registry)
        logger.info(
            "RuleEngine hot-swapped with %d active rules from database", new_registry.total_rules
        )

        try:
            from app.models.security_rule import SecurityRuleGroup
            from app.rules.models import RuleGroupInfo

            grp_stmt = select(SecurityRuleGroup)
            grp_res = await session.execute(grp_stmt)
            db_groups = grp_res.scalars().all()
            engine.clear_custom_groups()
            for dg in db_groups:
                engine.register_custom_group(
                    RuleGroupInfo(
                        id=dg.group_id,
                        name=dg.name,
                        description=dg.description,
                        target_category=dg.target_category,
                        is_builtin=dg.is_builtin,
                        rule_ids=list(dg.rule_ids or []),
                    )
                )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Could not refresh custom rule groups: %s", exc)

        return new_registry

    async def export_rules_to_yaml(
        self,
        session: AsyncSession,
        output_dir: Path | str | None = None,
    ) -> dict[str, int]:
        """Export all rules from database back into categorized YAML files under output_dir."""
        target_dir = Path(output_dir) if output_dir else self.rules_dir

        stmt = select(SecurityRule).order_by(SecurityRule.rule_id.asc())
        result = await session.execute(stmt)
        all_rules = list(result.scalars().all())

        server_cmds: list[SecurityRule] = []
        network_cmds: list[SecurityRule] = []
        code_rules: list[SecurityRule] = []

        for r in all_rules:
            if r.layer == "code":
                code_rules.append(r)
            elif r.target_category == "network":
                network_cmds.append(r)
            else:
                server_cmds.append(r)

        counts = {}
        if server_cmds:
            path = target_dir / "command" / "server_linux.yaml"
            dump_rules_to_yaml_file(
                server_cmds, path, header_comment="Linux server baseline command rules"
            )
            counts["server_command"] = len(server_cmds)

        if network_cmds:
            path = target_dir / "command" / "network_devices.yaml"
            dump_rules_to_yaml_file(
                network_cmds, path, header_comment="Network equipment baseline command rules"
            )
            counts["network_command"] = len(network_cmds)

        if code_rules:
            path = target_dir / "code" / "code_audit_rules.yaml"
            dump_rules_to_yaml_file(
                code_rules, path, header_comment="Code and configuration audit rules"
            )
            counts["code_audit"] = len(code_rules)

        return counts
