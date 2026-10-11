"""Collector Template Manager: Discovers, parses, and hot-reloads YAML inspection templates."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

import yaml

from app.schemas.collector import (
    CollectorCommandSchema,
    CollectorTemplateDetail,
    CollectorTemplateSummary,
)

logger = logging.getLogger(__name__)


def find_project_collectors_root() -> Path:
    """Locate the top-level `collectors/` directory across local and container environments."""
    env_dir = os.environ.get("HZ_COLLECTORS_DIR")
    if env_dir:
        p = Path(env_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

    current = Path(__file__).resolve().parent
    for parent in [current, *current.parents]:
        cand = parent / "collectors"
        if cand.is_dir():
            return cand

    fallback = Path.cwd() / "collectors"
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


class CollectorTemplateManager:
    """Manages file-driven inspection command templates with on-demand dynamic reloading."""

    def __init__(self, collectors_dir: Path | str | None = None) -> None:
        self.collectors_dir = (
            Path(collectors_dir) if collectors_dir is not None else find_project_collectors_root()
        )

    def _parse_yaml_file(self, file_path: Path) -> dict[str, Any] | None:
        """Safely read and parse a single YAML template file."""
        if not file_path.is_file():
            return None
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = yaml.safe_load(f)
                if isinstance(content, dict):
                    return content
                logger.warning(
                    "Collector template '%s' does not contain a top-level mapping, skipping.",
                    file_path.name,
                )
                return None
        except Exception as e:
            logger.warning(
                "Failed to parse collector template YAML '%s': %s",
                file_path.name,
                e,
            )
            return None

    def list_templates(self) -> list[CollectorTemplateSummary]:
        """Scan directory and return summaries of all valid templates."""
        if not self.collectors_dir.is_dir():
            return []

        summaries: list[CollectorTemplateSummary] = []
        files = sorted(
            [
                p
                for p in self.collectors_dir.iterdir()
                if p.is_file() and p.suffix.lower() in (".yaml", ".yml")
            ],
            key=lambda p: p.name,
        )

        for f in files:
            doc = self._parse_yaml_file(f)
            if doc is None:
                continue

            raw_name = doc.get("name")
            name = str(raw_name).strip() if raw_name else f.stem
            platform = str(doc.get("platform") or "linux")
            desc = doc.get("description")
            raw_cmds = doc.get("commands") or []
            valid_cmd_count = sum(
                1
                for c in raw_cmds
                if (isinstance(c, dict) and c.get("command")) or (isinstance(c, str) and c.strip())
            )

            summaries.append(
                CollectorTemplateSummary(
                    name=name,
                    platform=platform,
                    description=desc,
                    command_count=valid_cmd_count,
                    file_name=f.name,
                )
            )

        return summaries

    def get_template(self, name_or_stem: str) -> CollectorTemplateDetail | None:
        """Retrieve full details of a template matching either the explicit name or filename stem."""
        if not self.collectors_dir.is_dir():
            return None

        target = name_or_stem.strip().lower()
        if not target:
            return None

        files = sorted(
            [
                p
                for p in self.collectors_dir.iterdir()
                if p.is_file() and p.suffix.lower() in (".yaml", ".yml")
            ],
            key=lambda p: p.name,
        )

        for f in files:
            doc = self._parse_yaml_file(f)
            if doc is None:
                continue

            raw_name = doc.get("name")
            name = str(raw_name).strip() if raw_name else f.stem
            stem = f.stem

            if name.lower() == target or stem.lower() == target:
                default_timeout = float(doc.get("default_timeout_sec", 30.0))
                platform = str(doc.get("platform") or "linux")
                desc = doc.get("description")

                parsed_commands: list[CollectorCommandSchema] = []
                for item in doc.get("commands") or []:
                    if isinstance(item, str):
                        cmd_str = item.strip()
                        if cmd_str:
                            parsed_commands.append(
                                CollectorCommandSchema(
                                    command=cmd_str,
                                    timeout_sec=default_timeout,
                                    is_critical=True,
                                    description=None,
                                )
                            )
                    elif isinstance(item, dict):
                        cmd_str = str(item.get("command") or "").strip()
                        if not cmd_str:
                            continue
                        timeout = float(item.get("timeout_sec", default_timeout))
                        is_crit = bool(item.get("is_critical", True))
                        cmd_desc = item.get("description")
                        parsed_commands.append(
                            CollectorCommandSchema(
                                command=cmd_str,
                                timeout_sec=timeout,
                                is_critical=is_crit,
                                description=cmd_desc,
                            )
                        )

                return CollectorTemplateDetail(
                    name=name,
                    platform=platform,
                    description=desc,
                    default_timeout_sec=default_timeout,
                    file_name=f.name,
                    commands=parsed_commands,
                )

        return None


# Global singleton instance default
default_template_manager = CollectorTemplateManager()
