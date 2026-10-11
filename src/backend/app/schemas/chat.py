"""Pydantic schemas for AI Chat Sessions and Persisted Messages."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field


class ChatMessageResponse(BaseModel):
    """Serialized persisted chat message item."""

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="Message UUID")
    session_id: str = Field(..., description="Associated session ID")
    sequence: int = Field(..., description="Chronological sequence number")
    role: str = Field(..., description="Message role: user, assistant, system")
    content: str = Field(..., description="Message Markdown text")
    reasoning_content: str | None = Field(default=None, description="Optional reasoning/CoT text")
    extra_metadata: dict[str, Any] | None = Field(
        default=None,
        description="Extra metadata: agentType, agentName, targetDevice, codeBlock, gate",
    )
    created_at: datetime = Field(..., description="Creation timestamp")


class ChatSessionCreateRequest(BaseModel):
    """Payload to explicitly create a new chat session."""

    model_config = ConfigDict(extra="ignore")

    title: str | None = Field(default=None, max_length=128, description="Initial session title")
    agent_mode: Literal["single", "dual"] = Field(
        default="single",
        description="'single' for Unified SRE Specialist, 'dual' for Network / Server Specialists",
    )
    target_device_id: int | None = Field(default=None, description="Optional target device ID constraint")


class ChatSessionUpdateRequest(BaseModel):
    """Payload to update session attributes (e.g. rename title or archive)."""

    model_config = ConfigDict(extra="ignore")

    title: str | None = Field(default=None, max_length=128, description="Updated session title")
    is_archived: bool | None = Field(default=None, description="Archival state")


class ChatSessionSummaryResponse(BaseModel):
    """Summary of a chat session for list navigation."""

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="Session UUID")
    title: str = Field(..., description="Display title")
    agent_mode: str = Field(..., description="Configured agent mode")
    target_device_id: int | None = Field(default=None, description="Constrained target device ID")
    message_count: int = Field(..., description="Number of message turns in session")
    is_archived: bool = Field(..., description="Archival status")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last active timestamp")


class ChatSessionDetailResponse(BaseModel):
    """Full detail of a chat session including message history."""

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="Session UUID")
    title: str = Field(..., description="Display title")
    agent_mode: str = Field(..., description="Configured agent mode")
    target_device_id: int | None = Field(default=None, description="Constrained target device ID")
    summary: str | None = Field(default=None, description="Compressed historical summary")
    message_count: int = Field(..., description="Total message turn counter")
    is_archived: bool = Field(..., description="Archival status")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last active timestamp")
    messages: list[ChatMessageResponse] = Field(default_factory=list, description="Chronological message history")


class ChatSessionPageResponse(BaseModel):
    """Paginated collection of session summaries."""

    items: list[ChatSessionSummaryResponse]
    total: int
    limit: int
    offset: int
