"""Base abstract interface, result models, and exception hierarchy for device adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum
from types import TracebackType
from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field


class ExecutionStatus(str, Enum):
    """Execution status for device commands."""

    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"


class ExecutionResult(BaseModel):
    """Immutable execution result returned by device adapters."""

    model_config = ConfigDict(frozen=True)

    status: ExecutionStatus = Field(default=ExecutionStatus.SUCCESS, description="Execution status")
    stdout: str = Field(default="", description="Sanitized clean standard output")
    stderr: str = Field(default="", description="Sanitized clean standard error")
    exit_code: int = Field(default=0, description="Process exit code or pseudo exit code")
    duration_ms: float = Field(default=0.0, description="Execution duration in milliseconds")
    structured_data: dict[str, Any] | None = Field(
        default=None,
        description="Structured parsed JSON dictionary from python stdio pipeline or collectors",
    )
    raw_log_path: str | None = Field(
        default=None, description="Absolute or relative path to persistent raw session log file"
    )
    extra: dict[str, Any] = Field(
        default_factory=dict,
        description="Metadata dictionary such as matched security rule details",
    )


class DeviceAdapterError(Exception):
    """Base exception for all device adapter operations."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class DeviceConnectionError(DeviceAdapterError):
    """Raised when connection to the remote device fails or drops."""


class DeviceAuthError(DeviceAdapterError):
    """Raised when authentication (SSH credentials, AAA, or Enable/Super password) fails."""


class DeviceTimeoutError(DeviceAdapterError):
    """Raised when an operation or prompt wait times out."""


class DeviceCommandError(DeviceAdapterError):
    """Raised when command execution fails abnormally."""


class BaseDeviceAdapter(ABC):
    """Abstract base class for all protocol and device adapters."""

    def __init__(
        self,
        host: str,
        port: int = 22,
        username: str = "",
        password: str | None = None,
        private_key: str | None = None,
        timeout: float = 30.0,
        device_id: str | None = None,
        **kwargs: Any,
    ):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.private_key = private_key
        self.timeout = timeout
        self.device_id = device_id
        self.extra_params = kwargs
        self._is_connected = False

    @property
    def is_connected(self) -> bool:
        """Return whether the adapter has an active connection."""
        return self._is_connected

    @abstractmethod
    async def connect(self) -> None:
        """Establish connection to the remote asset."""

    @abstractmethod
    async def disconnect(self) -> None:
        """Close connection and release underlying resources."""

    @abstractmethod
    async def execute_command(self, cmd: str, timeout: float | None = None) -> ExecutionResult:
        """Execute a single command on the target asset."""

    @abstractmethod
    async def check_alive(self) -> bool:
        """Verify if the connection and remote service remain active."""

    async def __aenter__(self) -> Self:
        await self.connect()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.disconnect()
