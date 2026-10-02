"""Terminal Enter-key command interception and real-time defusal engine."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass

from app.rules.engine import RuleEngine
from app.rules.models import RuleVerdict, VerdictAction
from app.services.audit_service import AuditService
from app.terminal.line_buffer import LineBufferParser

logger = logging.getLogger(__name__)


@dataclass
class InterceptResult:
    """Result of processing a client keystroke chunk."""

    forward_to_remote: str  # Bytes/text to send to remote SSH process stdin
    inject_to_client: str  # ANSI message to emit back to client terminal
    is_blocked: bool = False
    is_approval_required: bool = False
    command: str | None = None
    verdict: RuleVerdict | None = None


class TerminalInterceptor:
    """Evaluates interactive keystrokes and defuses high-risk commands at Enter."""

    def __init__(
        self,
        device_id: int,
        device_name: str,
        category: str = "server",
        platform: str = "linux",
        operator: str = "anonymous",
        session_id: str = "",
        rule_engine: RuleEngine | None = None,
        audit_service: AuditService | None = None,
    ) -> None:
        self.device_id = device_id
        self.device_name = device_name
        self.category = category
        self.platform = platform
        self.operator = operator
        self.session_id = session_id
        self.rule_engine = rule_engine or RuleEngine()
        self.audit_service = audit_service
        self.parser = LineBufferParser()

    async def process_keystrokes(self, chunk: str) -> InterceptResult:
        """Process incoming raw keystrokes, intercepting Enter for security validation."""
        events = self.parser.feed(chunk)

        forward_parts: list[str] = []
        inject_parts: list[str] = []
        blocked = False
        approval_req = False
        evaluated_cmd: str | None = None
        last_verdict: RuleVerdict | None = None

        for event in events:
            if event.event_type != "enter":
                forward_parts.append(event.raw)
                continue

            # Enter event encountered
            cmd = event.command or ""
            if not cmd:
                # Empty enter (operator just hit enter on empty prompt)
                forward_parts.append(event.raw)
                continue

            evaluated_cmd = cmd
            start_eval = time.perf_counter()
            verdict = self.rule_engine.evaluate_command(
                cmd,
                category=self.category,
                platform=self.platform,
            )
            eval_duration_ms = (time.perf_counter() - start_eval) * 1000.0
            last_verdict = verdict

            if verdict.action == VerdictAction.BLOCK:
                blocked = True
                # Defuse remote execution: send Ctrl+C (\x03) instead of Enter
                forward_parts.append("\x03")
                rule_id = verdict.matched_rule_id or "SECURITY_RULE"
                reason = verdict.reason or "Prohibited command"
                warning_banner = (
                    f"\r\n\x1b[1;31m[hzrukaze Cockpit] CRITICAL DEFUSAL: "
                    f"Command '{cmd}' blocked by rule {rule_id} ({reason})\x1b[0m\r\n"
                )
                inject_parts.append(warning_banner)

                # Record blocked audit log
                if self.audit_service:
                    try:
                        await self.audit_service.log_command_execution(
                            trace_id=self.session_id or f"pty_{int(time.time())}",
                            device_id=self.device_id,
                            operator=self.operator,
                            command=cmd,
                            matched_rule_id=rule_id,
                            judgment_action="BLOCK",
                            exit_code=1,
                            duration_ms=eval_duration_ms,
                            output_snippet=warning_banner.strip(),
                        )
                    except Exception as exc:  # noqa: BLE001
                        logger.warning("Failed to record blocked terminal audit: %s", exc)

            elif verdict.action == VerdictAction.REQUIRE_APPROVAL:
                approval_req = True
                # Hold the enter; notify user that approval is needed
                rule_id = verdict.matched_rule_id or "APPROVAL_RULE"
                warning_banner = (
                    f"\r\n\x1b[1;33m[hzrukaze Cockpit] COMMAND PAUSED: "
                    f"Command '{cmd}' requires operator approval (rule: {rule_id})\x1b[0m\r\n"
                )
                inject_parts.append(warning_banner)

            else:
                # ALLOW
                forward_parts.append(event.raw)
                if self.audit_service:
                    try:
                        await self.audit_service.log_command_execution(
                            trace_id=self.session_id or f"pty_{int(time.time())}",
                            device_id=self.device_id,
                            operator=self.operator,
                            command=cmd,
                            matched_rule_id=verdict.matched_rule_id,
                            judgment_action="ALLOW",
                            exit_code=0,
                            duration_ms=eval_duration_ms,
                        )
                    except Exception as exc:  # noqa: BLE001
                        logger.debug("Failed to record allowed audit: %s", exc)

        return InterceptResult(
            forward_to_remote="".join(forward_parts),
            inject_to_client="".join(inject_parts),
            is_blocked=blocked,
            is_approval_required=approval_req,
            command=evaluated_cmd,
            verdict=last_verdict,
        )
