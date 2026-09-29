"""Domain models, verdicts, and exceptions for the security defense rule engine."""

from __future__ import annotations

import re
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class VerdictAction(str, Enum):
    """Decision action yielded by the security rule engine."""

    ALLOW = "ALLOW"
    BLOCK = "BLOCK"
    REQUIRE_APPROVAL = "REQUIRE_APPROVAL"
    REJECT = "REJECT"
    WARN = "WARN"


class RiskLevel(str, Enum):
    """Risk severity classification."""

    INFO = "INFO"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class RuleLayer(str, Enum):
    """Defense layer where the rule operates."""

    COMMAND = "command"
    CODE = "code"


class CompiledRule(BaseModel):
    """In-memory representation of a rule with a pre-compiled regular expression."""

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    rule_id: str
    layer: RuleLayer = RuleLayer.COMMAND
    name: str
    target_category: str = "all"
    target_platforms: list[str] = Field(default_factory=lambda: ["all"])
    env_scope: list[str] = Field(default_factory=lambda: ["all"])
    pattern_type: str = "regex"
    pattern: str
    compiled_pattern: re.Pattern[str] | None = None
    action: VerdictAction = VerdictAction.REQUIRE_APPROVAL
    risk_level: RiskLevel = RiskLevel.HIGH
    enabled: bool = True
    reason: str = ""

    def matches(self, text: str) -> bool:
        """Check whether the given text satisfies this rule's pattern."""
        if not self.enabled:
            return False

        stripped = text.strip()
        if self.pattern_type == "exact":
            return stripped == self.pattern.strip()
        elif self.pattern_type in ("regex", "multiline_regex"):
            if self.compiled_pattern is not None:
                return bool(self.compiled_pattern.search(text))
            flags = re.MULTILINE if self.pattern_type == "multiline_regex" else 0
            return bool(re.search(self.pattern, text, flags=flags))
        elif self.pattern_type == "glob":
            regex_pat = "^" + re.escape(self.pattern).replace(r"\*", ".*").replace(r"\?", ".") + "$"
            return bool(re.match(regex_pat, stripped))
        return False


class RuleVerdict(BaseModel):
    """Immutable verdict result produced after evaluating a command or code payload."""

    model_config = ConfigDict(frozen=True)

    action: VerdictAction
    matched_rule_id: str | None = None
    matched_rule_name: str | None = None
    risk_level: RiskLevel = RiskLevel.INFO
    reason: str = ""
    duration_us: float = 0.0
    command: str = ""
    ticket_id: str | None = None
    extra: dict[str, Any] = Field(default_factory=dict)

    @property
    def is_allowed(self) -> bool:
        """Check if execution is allowed without intervention."""
        return self.action == VerdictAction.ALLOW

    @property
    def is_blocked(self) -> bool:
        """Check if execution is strictly prohibited."""
        return self.action == VerdictAction.BLOCK

    @property
    def requires_approval(self) -> bool:
        """Check if human-in-the-loop approval is mandatory."""
        return self.action == VerdictAction.REQUIRE_APPROVAL


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------


class SecurityRuleError(Exception):
    """Base exception for all security rule violations and engine errors."""

    def __init__(self, message: str, verdict: RuleVerdict | None = None):
        super().__init__(message)
        self.verdict = verdict


class SecurityBlockError(SecurityRuleError):
    """Raised when a command strictly violates a BLOCK rule."""

    def __init__(self, verdict: RuleVerdict, message: str | None = None):
        detail = (
            message
            or f"Command '{verdict.command}' is strictly BLOCKED by rule [{verdict.matched_rule_id}]: {verdict.reason}"
        )
        super().__init__(detail, verdict=verdict)


class ApprovalRequiredError(SecurityRuleError):
    """Raised when a command matches a REQUIRE_APPROVAL rule and must pause for review."""

    def __init__(
        self, verdict: RuleVerdict, ticket_id: str | None = None, message: str | None = None
    ):
        ticket = ticket_id or verdict.ticket_id
        detail = (
            message
            or f"Command '{verdict.command}' requires approval under rule [{verdict.matched_rule_id}] (ticket: {ticket}): {verdict.reason}"
        )
        super().__init__(detail, verdict=verdict)
        self.ticket_id = ticket
