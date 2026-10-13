"""Security defense and code audit rule database model."""

from sqlalchemy import JSON, Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class SecurityRule(Base, TimestampMixin):
    """Real-time command interception and static code audit rule entity."""

    __tablename__ = "security_rules"

    rule_id: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        index=True,
        nullable=False,
        comment="Global unique rule code, e.g. CMD-LNX-001 or CODE-CFG-002",
    )
    layer: Mapped[str] = mapped_column(
        String(32),
        index=True,
        nullable=False,
        comment="Defense layer: 'command' (real-time) or 'code' (static audit)",
    )
    name: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        comment="Human-readable rule name",
    )
    target_category: Mapped[str] = mapped_column(
        String(32),
        index=True,
        default="all",
        nullable=False,
        comment="Asset category: server, network, or all",
    )
    target_platforms: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
        comment="Target platforms: ['linux-all'], ['cisco-ios'], etc.",
    )
    env_scope: Mapped[list[str]] = mapped_column(
        JSON,
        default=lambda: ["all"],
        nullable=False,
        comment="Effective environments: ['prod'], ['test'], ['all']",
    )
    pattern_type: Mapped[str] = mapped_column(
        String(32),
        default="regex",
        nullable=False,
        comment="Pattern matching algorithm: regex, exact, glob, multiline_regex",
    )
    pattern: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Matching pattern expression string",
    )
    action: Mapped[str] = mapped_column(
        String(32),
        default="REQUIRE_APPROVAL",
        nullable=False,
        comment="Verdict action: ALLOW, BLOCK, REQUIRE_APPROVAL, REJECT, WARN",
    )
    risk_level: Mapped[str] = mapped_column(
        String(32),
        index=True,
        default="HIGH",
        nullable=False,
        comment="Risk rating: INFO, LOW, MEDIUM, HIGH, CRITICAL",
    )
    enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        index=True,
        nullable=False,
        comment="Rule enablement toggle",
    )
    reason: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Explanation and remediation guidance for interception or approval",
    )

    def __repr__(self) -> str:
        return f"<SecurityRule(id={self.id}, rule_id='{self.rule_id}', action='{self.action}', risk='{self.risk_level}')>"


class SecurityRuleGroup(Base, TimestampMixin):
    """Persisted security rule group entity."""

    __tablename__ = "security_rule_groups"

    group_id: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        index=True,
        nullable=False,
        comment="Unique identifier for rule group, e.g. custom_dmz_group",
    )
    name: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        comment="Human-readable rule group name",
    )
    description: Mapped[str] = mapped_column(
        Text,
        default="",
        nullable=False,
        comment="Description of the rule group's scope and policy",
    )
    target_category: Mapped[str] = mapped_column(
        String(32),
        default="all",
        nullable=False,
        comment="Target asset category: all, server, network",
    )
    is_builtin: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="Flag indicating if the group is a protected system preset",
    )
    rule_ids: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
        comment="List of security rule codes belonging to this group",
    )

    def __repr__(self) -> str:
        return f"<SecurityRuleGroup(id={self.id}, group_id='{self.group_id}', name='{self.name}')>"

