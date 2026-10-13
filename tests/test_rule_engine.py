"""Unit and integration test suite for the security rule engine, registry, and gateway interception."""

import re

import pytest
from pydantic import ValidationError

from app.rules.dry_run import DryRunRequest, DryRunService
from app.rules.engine import RuleEngine
from app.rules.models import (
    ApprovalRequiredError,
    CompiledRule,
    RiskLevel,
    RuleVerdict,
    SecurityBlockError,
    SecurityRuleError,
    VerdictAction,
)
from app.rules.registry import RuleRegistry


def test_rule_verdict_immutability_and_defaults() -> None:
    """Verify that RuleVerdict is frozen and defaults work properly."""
    verdict = RuleVerdict(
        action=VerdictAction.ALLOW,
        matched_rule_id="CMD-LNX-001",
        matched_rule_name="Test Rule",
        risk_level=RiskLevel.LOW,
        reason="Safe test command",
        duration_us=45.2,
        command="ls -la",
    )
    assert verdict.is_allowed is True
    assert verdict.is_blocked is False
    assert verdict.requires_approval is False
    assert verdict.command == "ls -la"
    assert verdict.duration_us == 45.2

    # Should raise error when attempting to mutate frozen model
    with pytest.raises(ValidationError):
        verdict.action = VerdictAction.BLOCK  # type: ignore


def test_compiled_rule_pattern_matching() -> None:
    """Verify pattern matching behavior across exact, regex, and glob."""
    exact_rule = CompiledRule(
        rule_id="R-EXACT",
        name="Exact match test",
        pattern_type="exact",
        pattern="reboot",
        action=VerdictAction.REQUIRE_APPROVAL,
    )
    assert exact_rule.matches("reboot") is True
    assert exact_rule.matches("reboot now") is False

    regex_rule = CompiledRule(
        rule_id="R-REGEX",
        name="Regex test",
        pattern_type="regex",
        pattern=r"^rm\s+-(?:r[fF]|[fF]r)\s+(/|/\*|~)$",
        compiled_pattern=re.compile(r"^rm\s+-(?:r[fF]|[fF]r)\s+(/|/\*|~)$"),
        action=VerdictAction.BLOCK,
        risk_level=RiskLevel.CRITICAL,
    )
    assert regex_rule.matches("rm -rf /") is True
    assert regex_rule.matches("rm -rf /*") is True
    assert regex_rule.matches("rm -rf /tmp/test") is False

    glob_rule = CompiledRule(
        rule_id="R-GLOB",
        name="Glob test",
        pattern_type="glob",
        pattern="cat /proc/*",
        action=VerdictAction.ALLOW,
    )
    assert glob_rule.matches("cat /proc/cpuinfo") is True
    assert glob_rule.matches("cat /etc/shadow") is False


def test_typed_exceptions_contain_verdict() -> None:
    """Verify SecurityBlockError and ApprovalRequiredError carry verdict and metadata."""
    verdict_block = RuleVerdict(
        action=VerdictAction.BLOCK,
        matched_rule_id="CMD-LNX-001",
        reason="Root deletion forbidden",
        command="rm -rf /",
    )
    err = SecurityBlockError(verdict_block)
    assert isinstance(err, SecurityRuleError)
    assert err.verdict == verdict_block
    assert "strictly BLOCKED" in str(err)

    verdict_app = RuleVerdict(
        action=VerdictAction.REQUIRE_APPROVAL,
        matched_rule_id="CMD-LNX-005",
        reason="Server reboot requires approval",
        command="reboot",
        ticket_id="TICKET-1234",
    )
    err_app = ApprovalRequiredError(verdict_app)
    assert err_app.verdict == verdict_app
    assert err_app.ticket_id == "TICKET-1234"
    assert "requires approval" in str(err_app)


def test_rule_registry_bucketing_and_whitelist_fastpass() -> None:
    """Verify registry partitions rules properly and fast-passes whitelisted commands."""
    from app.rules.registry import RuleRegistry

    rules = [
        {
            "rule_id": "WL-001",
            "name": "Show commands whitelist",
            "target_category": "network",
            "target_platforms": ["cisco", "huawei"],
            "env_scope": ["all"],
            "pattern_type": "regex",
            "pattern": r"^(?:show|display)\s+.*",
            "action": "ALLOW",
            "risk_level": "INFO",
            "enabled": True,
            "reason": "Read-only inspection is safe",
        },
        {
            "rule_id": "BLK-001",
            "name": "Block erase startup-config",
            "target_category": "network",
            "target_platforms": ["cisco"],
            "env_scope": ["all"],
            "pattern_type": "regex",
            "pattern": r"^write\s+erase$",
            "action": "BLOCK",
            "risk_level": "CRITICAL",
            "enabled": True,
            "reason": "Forbidden to wipe startup config",
        },
        {
            "rule_id": "LNX-BLK",
            "name": "Block rm -rf /",
            "target_category": "server",
            "target_platforms": ["linux-all"],
            "env_scope": ["all"],
            "pattern_type": "regex",
            "pattern": r"^rm\s+-(?:r[fF]|[fF]r)\s+/$",
            "action": "BLOCK",
            "risk_level": "CRITICAL",
            "enabled": True,
            "reason": "Root deletion blocked",
        },
    ]

    registry = RuleRegistry.from_rules(rules)
    assert registry.total_rules == 3

    # 1. Whitelist fast-pass on Cisco
    v_wl = registry.evaluate(
        "show ip interface brief", category="network", platform="cisco_ios"
    )
    assert v_wl is not None
    assert v_wl.action == VerdictAction.ALLOW
    assert v_wl.matched_rule_id == "WL-001"
    assert v_wl.duration_us < 1000.0  # Ultra-low latency < 1ms

    # 2. Block on Cisco
    v_blk = registry.evaluate("write erase", category="network", platform="cisco_ios")
    assert v_blk is not None
    assert v_blk.action == VerdictAction.BLOCK
    assert v_blk.matched_rule_id == "BLK-001"

    # 3. Bucketing isolation: Linux rm -rf / does NOT affect network category
    v_net_rm = registry.evaluate("rm -rf /", category="network", platform="cisco_ios")
    assert v_net_rm is None

    # But DOES affect server category
    v_lnx_rm = registry.evaluate("rm -rf /", category="server", platform="ubuntu")
    assert v_lnx_rm is not None
    assert v_lnx_rm.action == VerdictAction.BLOCK
    assert v_lnx_rm.matched_rule_id == "LNX-BLK"


def test_rule_registry_conflict_resolution_most_restrictive() -> None:
    """Verify conflict resolution when multiple rules match: BLOCK > APPROVAL > ALLOW."""
    from app.rules.registry import RuleRegistry

    # Suppose two rules match the same command
    rules = [
        {
            "rule_id": "R-APP",
            "name": "Reboot needs approval",
            "target_category": "server",
            "target_platforms": ["all"],
            "pattern_type": "regex",
            "pattern": r"reboot",
            "action": "REQUIRE_APPROVAL",
            "risk_level": "HIGH",
        },
        {
            "rule_id": "R-BLK",
            "name": "Hard block emergency reboot",
            "target_category": "server",
            "target_platforms": ["all"],
            "pattern_type": "regex",
            "pattern": r"reboot\s+-f",
            "action": "BLOCK",
            "risk_level": "CRITICAL",
        },
    ]
    registry = RuleRegistry.from_rules(rules)

    # "reboot" matches only R-APP
    v1 = registry.evaluate("reboot", category="server", platform="linux")
    assert v1 is not None
    assert v1.action == VerdictAction.REQUIRE_APPROVAL
    assert v1.matched_rule_id == "R-APP"

    # "reboot -f" matches both R-APP and R-BLK -> BLOCK must win
    v2 = registry.evaluate("reboot -f", category="server", platform="linux")
    assert v2 is not None
    assert v2.action == VerdictAction.BLOCK
    assert v2.matched_rule_id == "R-BLK"


def test_rule_engine_permissive_vs_strict_mode() -> None:
    """Verify RuleEngine handles permissive default vs strict mode for unmatched commands."""
    from app.rules.engine import RuleEngine
    from app.rules.registry import RuleRegistry

    rules = [
        {
            "rule_id": "LNX-BLK",
            "name": "Block rm -rf /",
            "target_category": "server",
            "target_platforms": ["linux-all"],
            "pattern_type": "regex",
            "pattern": r"^rm\s+-(?:r[fF]|[fF]r)\s+/$",
            "action": "BLOCK",
            "risk_level": "CRITICAL",
        }
    ]
    registry = RuleRegistry.from_rules(rules)

    # 1. Permissive Mode (Default)
    engine_permissive = RuleEngine(registry, strict_mode=False)

    # Known bad command is blocked
    v_bad = engine_permissive.evaluate_command(
        "rm -rf /", category="server", platform="ubuntu"
    )
    assert v_bad.is_blocked is True
    assert v_bad.matched_rule_id == "LNX-BLK"

    # Unmatched normal command is allowed under permissive mode
    v_norm = engine_permissive.evaluate_command(
        "systemctl restart nginx", category="server", platform="ubuntu"
    )
    assert v_norm.is_allowed is True
    assert v_norm.matched_rule_id is None
    assert "Permissive default" in v_norm.reason

    # 2. Strict Mode
    engine_strict = RuleEngine(registry, strict_mode=True)
    v_strict = engine_strict.evaluate_command(
        "systemctl restart nginx", category="server", platform="ubuntu"
    )
    assert v_strict.requires_approval is True
    assert "Strict mode enabled" in v_strict.reason


def test_rule_engine_hot_swap_and_code_layer() -> None:
    """Verify registry hot-swapping and multi-line code scanning."""
    from app.rules.engine import RuleEngine
    from app.rules.registry import RuleRegistry

    engine = RuleEngine()
    # Initially empty registry, unmatched allowed
    v_init = engine.evaluate_command("reboot", category="server", platform="linux")
    assert v_init.is_allowed is True

    # Hot-swap in a new registry with reboot rule and a code-layer rule
    new_rules = [
        {
            "rule_id": "CMD-001",
            "name": "Reboot approval",
            "layer": "command",
            "target_category": "server",
            "target_platforms": ["all"],
            "pattern_type": "regex",
            "pattern": r"^reboot$",
            "action": "REQUIRE_APPROVAL",
        },
        {
            "rule_id": "CODE-001",
            "name": "Audit destructive python os.system",
            "layer": "code",
            "target_category": "server",
            "target_platforms": ["all"],
            "pattern_type": "multiline_regex",
            "pattern": r"os\.system\s*\(\s*['\"]rm\s+-rf",
            "action": "REJECT",
            "risk_level": "CRITICAL",
            "reason": "Hardcoded destructive shell invocation inside Python script",
        },
    ]
    engine.set_registry(RuleRegistry.from_rules(new_rules))

    # Next evaluation immediately reflects new registry
    v_swapped = engine.evaluate_command("reboot", category="server", platform="linux")
    assert v_swapped.requires_approval is True
    assert v_swapped.matched_rule_id == "CMD-001"

    # Test code-layer evaluation
    good_script = "import os\nprint('hello world')\n"
    v_code_good = engine.evaluate_code(good_script, category="server", platform="linux")
    assert v_code_good.action == VerdictAction.ALLOW

    bad_script = "import os\n\nos.system('rm -rf /tmp/data')\n"
    v_code_bad = engine.evaluate_code(bad_script, category="server", platform="linux")
    assert v_code_bad.action == VerdictAction.REJECT
    assert v_code_bad.matched_rule_id == "CODE-001"


def test_yaml_store_roundtrip_and_directory_loading(tmp_path) -> None:
    """Verify loading, dumping, and scanning rules from YAML files."""
    from app.rules.yaml_store import (
        dump_rules_to_yaml_file,
        load_rules_from_directory,
        load_rules_from_yaml_file,
    )

    sample_rules = [
        {
            "id": "TEST-001",
            "name": "Test Rule 1",
            "layer": "command",
            "target_category": "server",
            "target_platforms": ["ubuntu", "debian"],
            "pattern_type": "regex",
            "pattern": r"^rm\s+-rf\s+/",
            "action": "BLOCK",
            "risk_level": "CRITICAL",
            "reason": "Test reason",
        }
    ]

    target_file = tmp_path / "command" / "test_rules.yaml"
    dump_rules_to_yaml_file(sample_rules, target_file, header_comment="Test rules")

    assert target_file.is_file()

    # Load from file
    loaded = load_rules_from_yaml_file(target_file)
    assert len(loaded) == 1
    assert loaded[0]["rule_id"] == "TEST-001"
    assert loaded[0]["action"] == "BLOCK"
    assert loaded[0]["target_platforms"] == ["ubuntu", "debian"]

    # Load from directory
    collected = load_rules_from_directory(tmp_path)
    assert len(collected) == 1
    assert collected[0]["rule_id"] == "TEST-001"


@pytest.mark.asyncio
async def test_rule_sync_service_seed_and_export(tmp_path) -> None:
    """Verify RuleSyncService seed (insert-only), hot-swap, and export behaviors."""
    from unittest.mock import AsyncMock, MagicMock

    from app.models.security_rule import SecurityRule
    from app.rules.engine import RuleEngine
    from app.rules.sync import RuleSyncService
    from app.rules.yaml_store import dump_rules_to_yaml_file

    # 1. Prepare YAML rules
    disk_rules = [
        {
            "id": "CMD-001",
            "name": "Rule 1",
            "action": "BLOCK",
            "pattern": "rm -rf /",
        },
        {
            "id": "CMD-002",
            "name": "Rule 2",
            "action": "REQUIRE_APPROVAL",
            "pattern": "reboot",
        },
    ]
    yaml_dir = tmp_path / "rules"
    dump_rules_to_yaml_file(disk_rules, yaml_dir / "command" / "rules.yaml")

    sync_service = RuleSyncService(rules_dir=yaml_dir)

    # 2. Mock AsyncSession for seed: DB already has CMD-001, but NOT CMD-002
    mock_session = AsyncMock()
    mock_session.add = MagicMock()
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = ["CMD-001"]
    mock_session.execute.return_value = mock_result

    # Run seed_rules_from_yaml with overwrite=False (Web-first policy)
    inserted, skipped = await sync_service.seed_rules_from_yaml(
        mock_session, yaml_dir, overwrite=False
    )

    assert inserted == 1  # CMD-002 inserted
    assert skipped == 1  # CMD-001 preserved
    assert mock_session.add.call_count == 1
    mock_session.commit.assert_awaited_once()

    # 3. Test refresh_engine_from_db
    mock_rule = SecurityRule(
        rule_id="CMD-002",
        name="Rule 2",
        action="REQUIRE_APPROVAL",
        pattern="reboot",
        layer="command",
        target_category="server",
        target_platforms=["all"],
        env_scope=["all"],
        pattern_type="regex",
        risk_level="HIGH",
        enabled=True,
        reason="Approval required",
    )
    mock_active_result = MagicMock()
    mock_active_result.scalars.return_value.all.return_value = [mock_rule]
    mock_session.execute.return_value = mock_active_result

    engine = RuleEngine()
    new_reg = await sync_service.refresh_engine_from_db(mock_session, engine)
    assert new_reg.total_rules == 1
    assert engine.evaluate_command("reboot").requires_approval is True

    # 4. Test export_rules_to_yaml
    export_dir = tmp_path / "exported_rules"
    counts = await sync_service.export_rules_to_yaml(mock_session, export_dir)
    assert counts.get("server_command") == 1
    assert (export_dir / "command" / "server_linux.yaml").is_file()


def test_project_baseline_yaml_rules_syntax() -> None:
    """Verify that default project rules in rules/ directory parse with valid schemas and patterns."""
    from pathlib import Path

    from app.rules.registry import RuleRegistry
    from app.rules.yaml_store import load_rules_from_directory

    project_root = Path(__file__).resolve().parent.parent
    rules_dir = project_root / "rules"
    assert rules_dir.is_dir()

    rules = load_rules_from_directory(rules_dir)
    assert len(rules) >= 12  # 7 Linux + 6 Network baseline rules

    # Verify building registry from all baseline rules
    registry = RuleRegistry.from_rules(rules)
    assert registry.total_rules >= 12

    # Check Linux lethal commands are blocked
    v_rm = registry.evaluate("rm -rf /", category="server", platform="ubuntu")
    assert v_rm is not None and v_rm.action == VerdictAction.BLOCK

    v_mkfs = registry.evaluate(
        "mkfs.ext4 /dev/sdb1", category="server", platform="ubuntu"
    )
    assert v_mkfs is not None and v_mkfs.action == VerdictAction.BLOCK

    # Check Linux whitelist fast-pass
    v_up = registry.evaluate("uptime", category="server", platform="ubuntu")
    assert v_up is not None and v_up.action == VerdictAction.ALLOW

    # Check Network lethal commands are blocked
    v_erase = registry.evaluate("write erase", category="network", platform="cisco_ios")
    assert v_erase is not None and v_erase.action == VerdictAction.BLOCK

    # Check Network whitelist fast-pass
    v_show = registry.evaluate(
        "show running-config", category="network", platform="cisco_ios"
    )
    assert v_show is not None and v_show.action == VerdictAction.ALLOW


@pytest.mark.asyncio
async def test_gateway_security_interception_and_execution(tmp_path) -> None:
    """Verify DeviceAdapterGateway intercepts BLOCK and APPROVAL commands, and executes ALLOW."""
    from unittest.mock import AsyncMock, patch

    from app.adapters.base import ExecutionResult, ExecutionStatus
    from app.adapters.gateway import DeviceAdapterGateway
    from app.rules.engine import RuleEngine
    from app.rules.models import ApprovalRequiredError, SecurityBlockError
    from app.rules.registry import RuleRegistry

    rules = [
        {
            "rule_id": "BLK-LNX-001",
            "name": "Block rm -rf /",
            "target_category": "server",
            "target_platforms": ["linux-all"],
            "pattern_type": "regex",
            "pattern": r"^rm\s+-(?:r[fF]|[fF]r)\s+/$",
            "action": "BLOCK",
            "risk_level": "CRITICAL",
            "reason": "Root deletion forbidden",
        },
        {
            "rule_id": "APP-LNX-001",
            "name": "Reboot needs approval",
            "target_category": "server",
            "target_platforms": ["linux-all"],
            "pattern_type": "regex",
            "pattern": r"^reboot$",
            "action": "REQUIRE_APPROVAL",
            "risk_level": "HIGH",
            "reason": "Reboot requires approval",
        },
        {
            "rule_id": "WL-LNX-001",
            "name": "Uptime whitelist",
            "target_category": "server",
            "target_platforms": ["linux-all"],
            "pattern_type": "regex",
            "pattern": r"^uptime$",
            "action": "ALLOW",
            "risk_level": "INFO",
            "reason": "Safe uptime",
        },
    ]

    engine = RuleEngine(RuleRegistry.from_rules(rules))
    gw = DeviceAdapterGateway(base_log_dir=tmp_path, rule_engine=engine)

    device = {
        "id": "node-01",
        "category": "server",
        "platform": "ubuntu",
        "ip_address": "192.168.1.10",
        "port": 22,
    }

    # 1. Prohibited command: rm -rf / -> must raise SecurityBlockError
    with pytest.raises(SecurityBlockError) as exc_info:
        await gw.execute(device, "rm -rf /")

    assert exc_info.value.verdict is not None
    assert exc_info.value.verdict.matched_rule_id == "BLK-LNX-001"
    # Verify session log recorded the interception note
    log_file = tmp_path / "node-01"
    assert any(log_file.glob("*.log"))

    # 2. Sensitive command: reboot -> must raise ApprovalRequiredError
    with pytest.raises(ApprovalRequiredError) as exc_app:
        await gw.execute(device, "reboot")

    assert exc_app.value.verdict is not None
    assert exc_app.value.verdict.matched_rule_id == "APP-LNX-001"
    assert exc_app.value.ticket_id is not None
    assert exc_app.value.ticket_id.startswith("APPR_")

    # 3. Whitelisted or permissive command: uptime -> proceeds through adapter
    mock_adapter = AsyncMock()
    mock_adapter.execute_command.return_value = ExecutionResult(
        status=ExecutionStatus.SUCCESS,
        stdout="up 42 days",
        stderr="",
        exit_code=0,
        duration_ms=12.5,
    )

    with patch.object(gw, "create_adapter", return_value=mock_adapter):
        res = await gw.execute(device, "uptime")
        assert res.status == ExecutionStatus.SUCCESS
        assert res.stdout == "up 42 days"
        assert res.extra.get("matched_rule_id") == "WL-LNX-001"
        mock_adapter.execute_command.assert_awaited_once()

    # 4. Permissive fallback command: systemctl status nginx -> allowed and proceeds
    mock_adapter.reset_mock()
    mock_adapter.execute_command.return_value = ExecutionResult(
        status=ExecutionStatus.SUCCESS,
        stdout="active (running)",
        stderr="",
        exit_code=0,
        duration_ms=15.0,
    )
    with patch.object(gw, "create_adapter", return_value=mock_adapter):
        res_norm = await gw.execute(device, "systemctl status nginx")
        assert res_norm.status == ExecutionStatus.SUCCESS
        assert res_norm.stdout == "active (running)"
        mock_adapter.execute_command.assert_awaited_once()


def test_dry_run_service_simulation() -> None:
    """Verify DryRunService provides offline simulation with active and draft rules."""
    from app.rules.dry_run import DryRunRequest, DryRunService
    from app.rules.engine import RuleEngine
    from app.rules.registry import RuleRegistry

    rules = [
        {
            "rule_id": "CMD-001",
            "name": "Block rm -rf",
            "pattern": r"^rm\s+-rf\s+/",
            "action": "BLOCK",
            "risk_level": "CRITICAL",
            "target_category": "server",
            "target_platforms": ["all"],
        }
    ]
    engine = RuleEngine(RuleRegistry.from_rules(rules))
    service = DryRunService(engine)

    # 1. Simulate against active rule
    req = DryRunRequest(command="rm -rf /", category="server", platform="ubuntu")
    res = service.simulate(req)
    assert res.action == VerdictAction.BLOCK
    assert res.matched_rule_id == "CMD-001"
    assert "Matched [BLOCK]" in res.trace_summary
    assert res.duration_us >= 0.0

    # 2. Simulate against draft rules (temporary candidate rule)
    draft = [
        {
            "rule_id": "DRAFT-001",
            "name": "Draft test rule for apt-get upgrade",
            "pattern": r"^apt-get\s+upgrade",
            "action": "REQUIRE_APPROVAL",
            "risk_level": "MEDIUM",
            "target_category": "server",
            "target_platforms": ["all"],
        }
    ]
    req_draft = DryRunRequest(
        command="apt-get upgrade -y",
        category="server",
        platform="ubuntu",
        draft_rules=draft,
    )
    res_draft = service.simulate(req_draft)
    assert res_draft.action == VerdictAction.REQUIRE_APPROVAL
    assert res_draft.matched_rule_id == "DRAFT-001"

    # 3. Simulate unmatched command in permissive mode
    req_unmatched = DryRunRequest(
        command="ls -la", category="server", platform="ubuntu"
    )
    res_unmatched = service.simulate(req_unmatched)
    assert res_unmatched.action == VerdictAction.ALLOW
    assert res_unmatched.matched_rule_id is None


def test_builtin_rule_groups_definitions() -> None:
    """Verify built-in rule groups structure and expected IDs."""
    from app.rules.models import BUILTIN_RULE_GROUPS, get_builtin_rule_groups

    groups = get_builtin_rule_groups()
    assert len(groups) == 12
    group_ids = {g.id for g in groups}
    expected_ids = {
        "container_ops",
        "server_network_defense",
        "system_power_storage",
        "linux_readonly_diagnostic",
        "routing_protocol_defense",
        "interface_link_defense",
        "network_system_config",
        "network_readonly_telemetry",
        "linux_baseline",
        "network_baseline",
        "lethal_defense",
        "readonly_inspection",
    }
    assert group_ids == expected_ids

    linux_grp = BUILTIN_RULE_GROUPS["linux_baseline"]
    assert "CMD-LNX-001" in linux_grp.rule_ids
    assert "CMD-LNX-WL-001" in linux_grp.rule_ids

    lethal_grp = BUILTIN_RULE_GROUPS["lethal_defense"]
    assert "CMD-LNX-001" in lethal_grp.rule_ids
    assert "CMD-NET-001" in lethal_grp.rule_ids


def test_hierarchical_evaluation_precedence() -> None:
    """Verify precedence: Device Extra Rules > Device Assigned Groups > Global Baseline > Fallback."""
    # Setup global registry with baseline rules:
    # CMD-LNX-WL-001: ALLOW 'systemctl status nginx'
    # CMD-LNX-001: BLOCK 'rm -rf /'
    # CMD-LNX-005: REQUIRE_APPROVAL 'systemctl restart nginx'
    baseline_rules = [
        {
            "rule_id": "CMD-LNX-WL-001",
            "name": "Status whitelist",
            "pattern": r"^systemctl\s+status",
            "action": "ALLOW",
            "risk_level": "LOW",
            "target_category": "server",
            "target_platforms": ["all"],
        },
        {
            "rule_id": "CMD-LNX-001",
            "name": "Block root rm",
            "pattern": r"^rm\s+-rf\s+/",
            "action": "BLOCK",
            "risk_level": "CRITICAL",
            "target_category": "server",
            "target_platforms": ["all"],
        },
        {
            "rule_id": "CMD-LNX-005",
            "name": "Restart approval",
            "pattern": r"^systemctl\s+restart",
            "action": "REQUIRE_APPROVAL",
            "risk_level": "HIGH",
            "target_category": "server",
            "target_platforms": ["all"],
        },
    ]
    engine = RuleEngine(RuleRegistry.from_rules(baseline_rules))
    service = DryRunService(engine)

    # 1. Device Extra Rule overrides baseline
    # Whitelist command 'systemctl status nginx' is normally ALLOW, but device extra rule blocks it
    device_extra_block = [
        {
            "id": "DEV-EXT-001",
            "name": "Block nginx status on production bastion",
            "pattern": r"^systemctl\s+status\s+nginx",
            "action": "BLOCK",
            "risk_level": "CRITICAL",
            "reason": "Forbidden on isolated node",
        }
    ]
    req_extra_block = DryRunRequest(
        command="systemctl status nginx",
        category="server",
        platform="linux",
        extra_rules=device_extra_block,
    )
    res_extra_block = service.simulate(req_extra_block)
    assert res_extra_block.action == VerdictAction.BLOCK
    assert res_extra_block.matched_rule_id == "DEV-EXT-001"
    assert "Device Extra Rule" in res_extra_block.trace_summary

    # 2. Device Extra Rule can explicitly whitelist a command that baseline marks REQUIRE_APPROVAL
    device_extra_allow = [
        {
            "id": "DEV-EXT-002",
            "name": "Allow emergency restart nginx",
            "pattern": r"^systemctl\s+restart\s+nginx",
            "action": "ALLOW",
            "risk_level": "LOW",
            "reason": "Allowed for self-healing daemon",
        }
    ]
    req_extra_allow = DryRunRequest(
        command="systemctl restart nginx",
        category="server",
        platform="linux",
        extra_rules=device_extra_allow,
    )
    res_extra_allow = service.simulate(req_extra_allow)
    assert res_extra_allow.action == VerdictAction.ALLOW
    assert res_extra_allow.matched_rule_id == "DEV-EXT-002"

    # 3. Assigned rule group filtering:
    # If a device is only bound to 'readonly_inspection' (which only contains CMD-LNX-WL-001),
    # then 'systemctl restart nginx' will NOT match the group rules and falls through to global baseline
    req_group_bound = DryRunRequest(
        command="systemctl status nginx",
        category="server",
        platform="linux",
        rule_groups=["readonly_inspection"],
    )
    res_group_bound = service.simulate(req_group_bound)
    assert res_group_bound.action == VerdictAction.ALLOW
    assert res_group_bound.matched_rule_id == "CMD-LNX-WL-001"
    assert "Rule Group" in res_group_bound.trace_summary

    # 4. Engine evaluate_command with device object metadata
    class DummyDevice:
        category = "server"
        platform = "linux"
        extra_metadata = {
            "rule_groups": ["linux_baseline"],
            "extra_rules": [
                {
                    "id": "DEV-EXTRA-PAYMENT",
                    "name": "Block restart payment",
                    "pattern": r"^systemctl\s+restart\s+payment",
                    "action": "BLOCK",
                    "risk_level": "CRITICAL",
                    "reason": "Payment service locked",
                }
            ],
        }

    dev = DummyDevice()
    verdict_dev = engine.evaluate_command("systemctl restart payment", device=dev)
    assert verdict_dev.action == VerdictAction.BLOCK
    assert verdict_dev.matched_rule_id == "DEV-EXTRA-PAYMENT"

