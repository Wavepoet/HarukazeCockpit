"""Hardware, network device, and protocol adapters (SSH, AAA, Python JSON Pipeline, etc.)."""

from app.adapters.ansi import clean_terminal_output, normalize_newlines, strip_ansi
from app.adapters.base import (
    BaseDeviceAdapter,
    DeviceAdapterError,
    DeviceAuthError,
    DeviceCommandError,
    DeviceConnectionError,
    DeviceTimeoutError,
    ExecutionResult,
    ExecutionStatus,
)
from app.adapters.gateway import DeviceAdapterGateway
from app.adapters.linux import LinuxSSHAdapter
from app.adapters.network import VENDOR_CONFIGS, NetworkSSHAdapter, VendorDialectConfig

__all__ = [
    "VENDOR_CONFIGS",
    "BaseDeviceAdapter",
    "DeviceAdapterError",
    "DeviceAdapterGateway",
    "DeviceAuthError",
    "DeviceCommandError",
    "DeviceConnectionError",
    "DeviceTimeoutError",
    "ExecutionResult",
    "ExecutionStatus",
    "LinuxSSHAdapter",
    "NetworkSSHAdapter",
    "VendorDialectConfig",
    "clean_terminal_output",
    "normalize_newlines",
    "strip_ansi",
]
