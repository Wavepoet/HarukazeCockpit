"""Unit tests for TerminalInterceptor and AsciinemaRecorder."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.rules.engine import RuleEngine
from app.rules.registry import RuleRegistry
from app.services.audit_service import AuditService
from app.terminal.interceptor import TerminalInterceptor
from app.terminal.recorder import AsciinemaRecorder


@pytest.fixture
def mock_rule_engine() -> RuleEngine:
    rules = [
        {
            "rule_id": "CMD-BLK-001",
            "name": "Block root deletion",
            "pattern": r"^rm\s+-rf\s+/",
            "action": "BLOCK",
            "risk_level": "CRITICAL",
            "target_category": "server",
            "target_platforms": ["all"],
            "reason": "Root deletion strictly forbidden",
        },
        {
            "rule_id": "CMD-APP-001",
            "name": "Require reboot approval",
            "pattern": r"^reboot$",
            "action": "REQUIRE_APPROVAL",
            "risk_level": "HIGH",
            "target_category": "server",
            "target_platforms": ["all"],
            "reason": "Server reboot requires signoff",
        },
    ]
    registry = RuleRegistry.from_rules(rules)
    return RuleEngine(registry=registry)


@pytest.mark.asyncio
async def test_terminal_interceptor_allow_command(mock_rule_engine: RuleEngine):
    mock_audit = MagicMock(spec=AuditService)
    mock_audit.log_command_execution = AsyncMock(return_value=None)

    interceptor = TerminalInterceptor(
        device_id=1,
        device_name="srv-01",
        category="server",
        platform="ubuntu",
        operator="alice",
        session_id="pty-test-1",
        rule_engine=mock_rule_engine,
        audit_service=mock_audit,
    )

    res = await interceptor.process_keystrokes("uptime\r")
    assert res.is_blocked is False
    assert res.is_approval_required is False
    assert res.forward_to_remote == "uptime\r"
    assert res.inject_to_client == ""
    assert res.command == "uptime"
    mock_audit.log_command_execution.assert_called_once()
    assert mock_audit.log_command_execution.call_args.kwargs["judgment_action"] == "ALLOW"


@pytest.mark.asyncio
async def test_terminal_interceptor_block_and_defuse(mock_rule_engine: RuleEngine):
    mock_audit = MagicMock(spec=AuditService)
    mock_audit.log_command_execution = AsyncMock(return_value=None)

    interceptor = TerminalInterceptor(
        device_id=1,
        device_name="srv-01",
        category="server",
        platform="ubuntu",
        operator="bob",
        session_id="pty-test-2",
        rule_engine=mock_rule_engine,
        audit_service=mock_audit,
    )

    # 1. Type command without Enter
    res_partial = await interceptor.process_keystrokes("rm -rf /")
    assert res_partial.is_blocked is False
    assert res_partial.forward_to_remote == "rm -rf /"
    assert res_partial.inject_to_client == ""

    # 2. Operator hits Enter: Enter is intercepted and replaced by Ctrl+C (\x03)
    res_enter = await interceptor.process_keystrokes("\r")
    assert res_enter.is_blocked is True
    assert res_enter.is_approval_required is False
    assert res_enter.forward_to_remote == "\x03"
    assert "CRITICAL DEFUSAL" in res_enter.inject_to_client
    assert "CMD-BLK-001" in res_enter.inject_to_client
    assert "\x1b[1;31m" in res_enter.inject_to_client  # Bright red ANSI escape

    mock_audit.log_command_execution.assert_called_once()
    assert mock_audit.log_command_execution.call_args.kwargs["judgment_action"] == "BLOCK"
    assert mock_audit.log_command_execution.call_args.kwargs["command"] == "rm -rf /"


@pytest.mark.asyncio
async def test_terminal_interceptor_require_approval(mock_rule_engine: RuleEngine):
    interceptor = TerminalInterceptor(
        device_id=1,
        device_name="srv-01",
        category="server",
        platform="ubuntu",
        operator="charlie",
        session_id="pty-test-3",
        rule_engine=mock_rule_engine,
    )

    res = await interceptor.process_keystrokes("reboot\r")
    assert res.is_blocked is False
    assert res.is_approval_required is True
    # Enter is held back
    assert res.forward_to_remote == "reboot"
    assert "COMMAND PAUSED" in res.inject_to_client
    assert "\x1b[1;33m" in res.inject_to_client  # Yellow ANSI escape


def test_asciinema_recorder_lifecycle(tmp_path: Path):
    cast_file = tmp_path / "recordings" / "test_session.cast"
    recorder = AsciinemaRecorder(output_path=cast_file, width=120, height=36, title="test-audit")

    recorder.start()
    recorder.record_output("root@node:~# ")
    recorder.record_input("uname -a\r")
    recorder.record_output("Linux srv-01 6.8.0-generic\r\n")

    sha256 = recorder.close()
    assert sha256 is not None
    assert len(sha256) == 64
    assert cast_file.exists()

    with open(cast_file, encoding="utf-8") as f:
        lines = [json.loads(line) for line in f]

    # Verify header
    header = lines[0]
    assert header["version"] == 2
    assert header["width"] == 120
    assert header["height"] == 36
    assert header["title"] == "test-audit"

    # Verify event lines
    assert len(lines) == 4
    assert lines[1][1] == "o"
    assert lines[1][2] == "root@node:~# "
    assert lines[2][1] == "i"
    assert lines[2][2] == "uname -a\r"
    assert lines[3][1] == "o"
    assert lines[3][2] == "Linux srv-01 6.8.0-generic\r\n"
