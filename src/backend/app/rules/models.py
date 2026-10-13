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


# ---------------------------------------------------------------------------
# Rule Groups
# ---------------------------------------------------------------------------


class RuleGroupInfo(BaseModel):
    """Metadata describing a collection of associated security rules."""

    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    description: str
    target_category: str = "all"
    is_builtin: bool = True
    rule_ids: list[str] = Field(default_factory=list)


BUILTIN_RULE_GROUPS: dict[str, RuleGroupInfo] = {
    # 1. 细粒度 Linux 领域安全组
    "container_ops": RuleGroupInfo(
        id="container_ops",
        name="容器治理",
        description="针对 Docker、Podman 等容器环境的操作防线，对容器与虚拟网络清理、镜像删除要求审批，只读诊断放行。",
        target_category="server",
        is_builtin=True,
        rule_ids=[
            "CMD-LNX-007",
            "CMD-LNX-WL-001",
        ],
    ),
    "server_network_defense": RuleGroupInfo(
        id="server_network_defense",
        name="主机网络防线",
        description="针对 Linux 宿主机网络与防火墙策略的防线，对清空 iptables/nftables 规则链等高危网络阻断操作实施拦截与审批。",
        target_category="server",
        is_builtin=True,
        rule_ids=[
            "CMD-LNX-006",
            "CMD-LNX-WL-001",
        ],
    ),
    "system_power_storage": RuleGroupInfo(
        id="system_power_storage",
        name="系统底层防线",
        description="守护 Linux 主机底层存储与电源状态，对清盘、裸盘格式化、扇区直写、关机和重启强制阻断或审批。",
        target_category="server",
        is_builtin=True,
        rule_ids=[
            "CMD-LNX-001",
            "CMD-LNX-002",
            "CMD-LNX-003",
            "CMD-LNX-004",
            "CMD-LNX-005",
        ],
    ),
    "linux_readonly_diagnostic": RuleGroupInfo(
        id="linux_readonly_diagnostic",
        name="主机只读诊断",
        description="适用于低权限巡检探针与日常状态摸底，包含 top、free、df、ps、uname、uptime 等常规安全指令免审速通。",
        target_category="server",
        is_builtin=True,
        rule_ids=[
            "CMD-LNX-WL-001",
        ],
    ),

    # 2. 细粒度网络设备领域安全组
    "routing_protocol_defense": RuleGroupInfo(
        id="routing_protocol_defense",
        name="核心路由协议保护",
        description="针对 BGP、OSPF 等动态路由协议的防线，对对等体重置与进程重启强制审批，防止引发全网路由漂移或黑洞。",
        target_category="network",
        is_builtin=True,
        rule_ids=[
            "CMD-NET-005",
            "CMD-NET-WL-001",
            "CMD-NET-WL-002",
        ],
    ),
    "interface_link_defense": RuleGroupInfo(
        id="interface_link_defense",
        name="核心接口防护",
        description="针对交换机与路由器物理接口、聚合链路（Trunk/Port-Channel）的状态变更实施保护，关闭接口强制审批。",
        target_category="network",
        is_builtin=True,
        rule_ids=[
            "CMD-NET-004",
            "CMD-NET-WL-001",
        ],
    ),
    "network_system_config": RuleGroupInfo(
        id="network_system_config",
        name="网络系统红线",
        description="针对网络设备操作系统与存储的绝对安全红线，严禁擦除启动配置（write erase）、格式化 flash 与无序重启。",
        target_category="network",
        is_builtin=True,
        rule_ids=[
            "CMD-NET-001",
            "CMD-NET-002",
            "CMD-NET-003",
        ],
    ),
    "network_readonly_telemetry": RuleGroupInfo(
        id="network_readonly_telemetry",
        name="网络全息遥测",
        description="针对网络设备全套只读状态采集（show、display、ping、traceroute），提供零阻断免审速通通道。",
        target_category="network",
        is_builtin=True,
        rule_ids=[
            "CMD-NET-WL-001",
            "CMD-NET-WL-002",
        ],
    ),

    # 3. 跨领域聚合基线与历史兼容别名 (Composite Baseline Aliases)
    "linux_baseline": RuleGroupInfo(
        id="linux_baseline",
        name="Linux 基线",
        description="针对 Linux 服务器主机的综合基线，涵盖系统底层、主机网络、容器治理与只读诊断全套规则。",
        target_category="server",
        is_builtin=True,
        rule_ids=[
            "CMD-LNX-001",
            "CMD-LNX-002",
            "CMD-LNX-003",
            "CMD-LNX-004",
            "CMD-LNX-005",
            "CMD-LNX-006",
            "CMD-LNX-007",
            "CMD-LNX-WL-001",
        ],
    ),
    "network_baseline": RuleGroupInfo(
        id="network_baseline",
        name="网络基线",
        description="针对 Cisco/Huawei/H3C/Arista 网络设备的综合基线，涵盖配置红线、接口保护、路由防漂移与全息遥测。",
        target_category="network",
        is_builtin=True,
        rule_ids=[
            "CMD-NET-001",
            "CMD-NET-002",
            "CMD-NET-003",
            "CMD-NET-004",
            "CMD-NET-005",
            "CMD-NET-WL-001",
            "CMD-NET-WL-002",
        ],
    ),
    "lethal_defense": RuleGroupInfo(
        id="lethal_defense",
        name="高危拦截",
        description="跨平台绝对防御组，汇集系统清盘、配置擦除、裸盘与存储格式化等致命毁灭性操作，凡命中一律严禁执行。",
        target_category="all",
        is_builtin=True,
        rule_ids=[
            "CMD-LNX-001",
            "CMD-LNX-002",
            "CMD-NET-001",
            "CMD-NET-003",
        ],
    ),
    "readonly_inspection": RuleGroupInfo(
        id="readonly_inspection",
        name="只读巡检",
        description="适用于低权限 Agent 探针或自动化日常巡检，汇集全平台性能、状态、链路与端口只读诊断白名单指令。",
        target_category="all",
        is_builtin=True,
        rule_ids=[
            "CMD-LNX-WL-001",
            "CMD-NET-WL-001",
            "CMD-NET-WL-002",
        ],
    ),
}


def get_builtin_rule_groups() -> list[RuleGroupInfo]:
    """Return list of out-of-the-box built-in rule groups."""
    return list(BUILTIN_RULE_GROUPS.values())
