"""Pydantic schemas for file-driven inspection collector templates."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class CollectorCommandSchema(BaseModel):
    """Single inspection command specification with timeout and criticality."""

    model_config = ConfigDict(extra="ignore")

    command: str = Field(..., min_length=1, description="Command string to execute on the remote device")
    timeout_sec: float = Field(default=30.0, ge=1.0, le=600.0, description="Command execution timeout in seconds")
    is_critical: bool = Field(default=True, description="Whether command failure halts workflow execution")
    description: str | None = Field(default=None, description="Optional command purpose note")


class CollectorTemplateSummary(BaseModel):
    """Summary item for collector templates listing."""

    model_config = ConfigDict(from_attributes=True)

    name: str = Field(..., description="Unique template identifier")
    platform: str = Field(default="linux", description="Target platform/OS hint")
    description: str | None = Field(default=None, description="Human-readable template description")
    command_count: int = Field(default=0, ge=0, description="Total number of commands defined")
    file_name: str = Field(..., description="Source YAML filename on disk")


class CollectorTemplateDetail(BaseModel):
    """Full detail of a collector template including command list."""

    model_config = ConfigDict(from_attributes=True)

    name: str = Field(..., description="Unique template identifier")
    platform: str = Field(default="linux", description="Target platform/OS hint")
    description: str | None = Field(default=None, description="Human-readable template description")
    default_timeout_sec: float = Field(default=30.0, ge=1.0, le=600.0, description="Default timeout fallback")
    file_name: str = Field(..., description="Source YAML filename on disk")
    commands: list[CollectorCommandSchema] = Field(default_factory=list, description="Ordered inspection commands")
