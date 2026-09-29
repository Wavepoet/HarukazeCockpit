"""Pydantic schemas and enums for Agent Multi-Language Execution Sandbox."""

from __future__ import annotations

import hashlib
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class LanguageType(str, Enum):
    """Supported execution languages."""

    PYTHON = "python"
    BASH = "bash"


class AgentProfile(str, Enum):
    """Agent role profiles mapping to specialized container images."""

    BASE = "base"
    NETWORK = "network"
    SERVER = "server"


# Mapping from AgentProfile to container image tag
PROFILE_IMAGE_MAP: dict[AgentProfile, str] = {
    AgentProfile.BASE: "hzrukaze-sandbox-base:latest",
    AgentProfile.NETWORK: "hzrukaze-sandbox-network:latest",
    AgentProfile.SERVER: "hzrukaze-sandbox-server:latest",
}


class SandboxException(Exception):
    """Base exception for sandbox execution errors."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class SelfTargetViolationError(SandboxException):
    """Raised when an execution request targets the host platform or internal infrastructure."""


class SandboxTimeoutError(SandboxException):
    """Raised when sandbox execution exceeds wall-clock timeout limit."""


class SandboxExecutionError(SandboxException):
    """Raised when container creation, startup, or execution fails unexpectedly."""


class SandboxExecutionRequest(BaseModel):
    """Payload to request an ephemeral script execution inside a secure sandbox."""

    model_config = ConfigDict(extra="ignore")

    code: str = Field(..., min_length=1, description="Script content to execute in the sandbox")
    language: LanguageType = Field(
        default=LanguageType.PYTHON,
        description="Programming/scripting language (python or bash)",
    )
    profile: AgentProfile = Field(
        default=AgentProfile.BASE,
        description="Agent role profile determining pre-installed tools and libraries",
    )
    stdin: str | None = Field(
        default=None,
        description="Optional standard input stream to pipe into the script",
    )
    env: dict[str, str] = Field(
        default_factory=dict,
        description="Optional custom environment variables passed to the execution environment",
    )
    timeout_seconds: float = Field(
        default=15.0,
        ge=1.0,
        le=60.0,
        description="Wall-clock execution timeout in seconds (1.0 to 60.0, default: 15.0)",
    )
    target_ips: list[str] = Field(
        default_factory=list,
        description="Target IP addresses referenced by the script or agent for self-target checks",
    )

    @property
    def code_hash(self) -> str:
        """Calculate SHA256 fingerprint of the code payload."""
        return hashlib.sha256(self.code.encode("utf-8")).hexdigest()

    @property
    def image_name(self) -> str:
        """Resolve container image name based on the requested agent profile."""
        return PROFILE_IMAGE_MAP.get(self.profile, PROFILE_IMAGE_MAP[AgentProfile.BASE])


class SandboxExecutionResult(BaseModel):
    """Standardized response schema after sandbox execution."""

    model_config = ConfigDict(extra="ignore")

    stdout: str = Field(default="", description="Captured standard output stream")
    stderr: str = Field(default="", description="Captured standard error stream")
    exit_code: int = Field(default=0, description="Process exit code (0 indicates success)")
    execution_time_ms: float = Field(
        default=0.0,
        ge=0.0,
        description="Execution duration in milliseconds",
    )
    is_truncated: bool = Field(
        default=False,
        description="True if output exceeded the maximum buffer limit (64KB) and was truncated",
    )
    is_timeout: bool = Field(
        default=False,
        description="True if execution was forcibly terminated due to wall-clock timeout",
    )
    error_message: str | None = Field(
        default=None,
        description="High-level error message if execution failed before or during containment",
    )
    code_hash: str = Field(
        default="",
        description="SHA256 fingerprint of the executed code",
    )
    container_id: str | None = Field(
        default=None,
        description="Short container ID of the ephemeral container",
    )
