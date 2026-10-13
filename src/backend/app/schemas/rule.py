"""Pydantic schemas for security rules management and dry-run evaluation."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class SecurityRuleCreateRequest(BaseModel):
    """Payload for creating a new security rule."""

    model_config = ConfigDict(extra="forbid")

    rule_id: str = Field(..., min_length=3, max_length=64, description="Unique rule code (e.g. CMD-LNX-099)")
    name: str = Field(..., min_length=1, max_length=128, description="Rule display name")
    category: str = Field(..., pattern="^(command|code)$", description="'command' or 'code'")
    platform: str = Field(default="all", max_length=32, description="Target platform (linux, network, all)")
    pattern: str = Field(..., min_length=1, description="Regex pattern")
    action: str = Field(..., pattern="^(ALLOW|BLOCK|REQUIRE_APPROVAL)$", description="Rule action")
    risk_level: str = Field(default="MEDIUM", pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$", description="Risk level")
    description: str = Field(default="", description="Rule rationale")
    enabled: bool = Field(default=True, description="Whether rule is active")


class SecurityRuleUpdateRequest(BaseModel):
    """Payload for modifying an existing security rule."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, max_length=128)
    category: str | None = Field(default=None, pattern="^(command|code)$")
    platform: str | None = Field(default=None, max_length=32)
    pattern: str | None = Field(default=None)
    action: str | None = Field(default=None, pattern="^(ALLOW|BLOCK|REQUIRE_APPROVAL)$")
    risk_level: str | None = Field(default=None, pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$")
    description: str | None = Field(default=None)
    enabled: bool | None = Field(default=None)


class SecurityRuleResponse(BaseModel):
    """View model for a persisted security rule."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    rule_id: str
    name: str
    category: str
    platform: str
    pattern: str
    action: str
    risk_level: str
    description: str | None = None
    enabled: bool
    created_at: datetime
    updated_at: datetime


class SecurityRulePageResponse(BaseModel):
    """Paginated list of security rules."""

    model_config = ConfigDict(from_attributes=True)

    total: int
    items: list[SecurityRuleResponse]
    page: int
    limit: int


class RuleGroupResponse(BaseModel):
    """View model for a security rule group."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str
    target_category: str = "all"
    is_builtin: bool = True
    rule_ids: list[str] = Field(default_factory=list)


class RuleGroupCreateRequest(BaseModel):
    """Payload for creating a new custom security rule group."""

    model_config = ConfigDict(extra="ignore")

    id: str | None = Field(default=None, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$", description="Unique rule group ID (e.g. custom_web_group)")
    group_id: str | None = Field(default=None, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$", description="Alias for id")
    name: str = Field(..., min_length=1, max_length=128, description="Human-readable rule group name")
    description: str = Field(default="", description="Description of the rule group")
    target_category: str = Field(default="all", max_length=32, description="Target asset category: all, server, network")
    rule_ids: list[str] = Field(default_factory=list, description="List of rule IDs to include in this group")


class DryRunRequest(BaseModel):
    """Payload for pre-flight dry-run evaluation."""

    model_config = ConfigDict(extra="ignore")

    commands: list[str] = Field(..., min_length=1, description="Candidate commands to evaluate")
    device_id: int | None = Field(default=None, description="Optional target device ID for platform detection")
    category: str = Field(default="command", pattern="^(command|code)$")
    rule_groups: list[str] | None = Field(default=None, description="Optional list of rule group IDs")
    extra_rules: list[dict[str, Any]] | None = Field(default=None, description="Optional extra custom rules")


class DryRunResponse(BaseModel):
    """Result of zero-side-effect dry-run evaluation."""

    model_config = ConfigDict(extra="ignore")

    verdict: str
    risk_level: str
    matched_rules: list[str]
    audit_reasons: list[str]
    evaluated_count: int
    details: list[dict[str, Any]] = Field(default_factory=list)
