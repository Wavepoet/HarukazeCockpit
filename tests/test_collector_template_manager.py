"""Unit tests for CollectorTemplateManager service."""

from pathlib import Path

from app.services.snapshot.template_manager import CollectorTemplateManager


def test_list_templates_from_existing_collectors_dir() -> None:
    """Verify loading from the pre-seeded collectors/ directory."""
    manager = CollectorTemplateManager()
    templates = manager.list_templates()
    assert len(templates) >= 3

    names = {t.name for t in templates}
    assert "cisco-default-inspection" in names
    assert "huawei-default-inspection" in names
    assert "linux-default-inspection" in names

    cisco_summary = next(t for t in templates if t.name == "cisco-default-inspection")
    assert cisco_summary.command_count == 3
    assert cisco_summary.platform == "cisco_ios"
    assert cisco_summary.file_name == "cisco-default.yaml"


def test_get_template_by_name_and_by_stem() -> None:
    """Verify getting template detail by explicit name and by filename stem."""
    manager = CollectorTemplateManager()

    # Query by explicit name
    cisco = manager.get_template("cisco-default-inspection")
    assert cisco is not None
    assert cisco.name == "cisco-default-inspection"
    assert len(cisco.commands) == 3
    assert cisco.commands[0].command == "show running-config"
    assert cisco.commands[0].timeout_sec == 60.0
    assert cisco.commands[0].is_critical is True

    # Query by stem (without .yaml)
    cisco_by_stem = manager.get_template("cisco-default")
    assert cisco_by_stem is not None
    assert cisco_by_stem.name == "cisco-default-inspection"


def test_template_fallbacks_and_defaults(tmp_path: Path) -> None:
    """Verify fallback name from filename stem, default timeouts, and criticality defaults."""
    tpl_file = tmp_path / "custom-firewall.yaml"
    tpl_file.write_text(
        """
platform: fortinet
commands:
  - get system status
  - command: diagnose sys top 1 10
    description: Check top processes
""",
        encoding="utf-8",
    )

    manager = CollectorTemplateManager(collectors_dir=tmp_path)
    summaries = manager.list_templates()
    assert len(summaries) == 1
    assert summaries[0].name == "custom-firewall"  # Fell back to stem
    assert summaries[0].command_count == 2

    detail = manager.get_template("custom-firewall")
    assert detail is not None
    assert detail.name == "custom-firewall"
    assert detail.platform == "fortinet"
    assert len(detail.commands) == 2

    cmd1 = detail.commands[0]
    assert cmd1.command == "get system status"
    assert cmd1.timeout_sec == 30.0  # default
    assert cmd1.is_critical is True  # default
    assert cmd1.description is None

    cmd2 = detail.commands[1]
    assert cmd2.command == "diagnose sys top 1 10"
    assert cmd2.timeout_sec == 30.0
    assert cmd2.is_critical is True
    assert cmd2.description == "Check top processes"


def test_malformed_yaml_tolerance(tmp_path: Path) -> None:
    """Verify malformed YAML files are ignored gracefully without raising exceptions."""
    bad_file = tmp_path / "broken.yaml"
    bad_file.write_text("invalid: [unclosed yaml", encoding="utf-8")

    good_file = tmp_path / "good.yaml"
    good_file.write_text("name: good-tpl\ncommands:\n  - ping 127.0.0.1", encoding="utf-8")

    manager = CollectorTemplateManager(collectors_dir=tmp_path)
    templates = manager.list_templates()
    assert len(templates) == 1
    assert templates[0].name == "good-tpl"

    assert manager.get_template("broken") is None
    assert manager.get_template("good-tpl") is not None
