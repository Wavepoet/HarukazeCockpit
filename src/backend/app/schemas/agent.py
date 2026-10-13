"""Pydantic schemas for AI Agent Chat Gateway, LLM proxy, and streaming events."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class LLMConfig(BaseModel):
    """Configuration for upstream OpenAI/DeepSeek-compatible LLM endpoint."""

    model_config = ConfigDict(extra="ignore")

    endpoint: str | None = Field(default=None, description="Upstream base URL, e.g. https://api.deepseek.com/v1")
    api_key: str | None = Field(default=None, description="API Key for bearer authentication")
    model: str | None = Field(default=None, description="Target model name, e.g. deepseek-chat")


class ChatMessageItem(BaseModel):
    """Historical conversation turn item."""

    model_config = ConfigDict(extra="ignore")

    role: Literal["user", "assistant", "system"] = Field(..., description="Message author role")
    content: str = Field(..., description="Text content of message")


class CustomSkillItem(BaseModel):
    """Custom uploaded skill metadata and instruction prompt."""

    model_config = ConfigDict(extra="ignore")

    id: str | None = None
    name: str = ""
    description: str | None = None
    content: str = ""


class AgentChatRequest(BaseModel):
    """Request payload for /api/v1/agent/chat."""

    model_config = ConfigDict(extra="ignore")

    message: str = Field(..., min_length=1, description="Operator user query or prompt")
    session_id: str | None = Field(default=None, description="Optional chat session ID for persistence")
    history: list[ChatMessageItem] = Field(default_factory=list, description="Prior conversation turns")
    agent_mode: Literal["single", "dual"] = Field(
        default="single",
        description="'single' for Unified SRE Specialist, 'dual' for Network/Host collaborative specialists",
    )
    llm_config: LLMConfig | None = Field(default=None, description="Optional per-request LLM configuration override")
    target_device_id: str | None = Field(default=None, description="Optional target device ID constraint")
    skills: list[str] = Field(default_factory=list, description="List of enabled skill IDs")
    custom_skills: list[CustomSkillItem] = Field(
        default_factory=list, description="Optional custom user-uploaded skills with instruction content"
    )


class AgentMetaEvent(BaseModel):
    """Metadata event emitted at stream initialization."""

    session_id: str | None = Field(default=None, description="Active or newly provisioned session ID")
    agent_role: Literal["unified", "net", "svr"] = Field(..., description="Active agent persona role")
    agent_name: str = Field(..., description="Human-readable persona name")
    target_device: str | None = Field(default=None, description="Inferred or explicitly targeted device")


class AgentDeltaEvent(BaseModel):
    """Incremental narrative/code token emitted by LLM stream."""

    content: str = Field(..., description="Token delta content")


class AgentGateEvent(BaseModel):
    """Security gate interception event when candidate command triggers RuleEngine."""

    gate_id: str = Field(..., description="Unique approval gate trace ID")
    verdict: Literal["ALLOW", "REQUIRE_APPROVAL", "BLOCK"] = Field(..., description="Rule evaluation verdict")
    risk_level: str = Field(..., description="Assessed risk level: LOW, MEDIUM, HIGH, CRITICAL")
    matched_rule: str = Field(..., description="Identifier of the rule matched")
    command: str = Field(..., description="Candidate CLI command text evaluated")


class AgentDoneEvent(BaseModel):
    """Terminal stream event."""

    finish_reason: Literal["stop", "error", "interrupted"] = Field(..., description="Stream termination reason")
    error_message: str | None = Field(default=None, description="Error message if terminated with error")
