"""Pre-seeded built-in inspection profile definitions."""

from __future__ import annotations

from typing import Any

BUILTIN_PROFILES: list[dict[str, Any]] = [
    {
        "name": "cisco-default-inspection",
        "description": "思科网络设备标准巡检快照 (配置、接口与路由)",
        "target_platform": "cisco",
        "is_builtin": True,
        "commands": [
            {"command": "show running-config", "timeout_sec": 60, "is_critical": True},
            {"command": "show ip interface brief", "timeout_sec": 15, "is_critical": False},
            {"command": "show ip route", "timeout_sec": 20, "is_critical": False},
        ],
    },
    {
        "name": "huawei-default-inspection",
        "description": "华为网络设备标准巡检快照 (配置、接口与路由)",
        "target_platform": "huawei",
        "is_builtin": True,
        "commands": [
            {"command": "display current-configuration", "timeout_sec": 60, "is_critical": True},
            {"command": "display ip interface brief", "timeout_sec": 15, "is_critical": False},
            {"command": "display ip routing-table", "timeout_sec": 20, "is_critical": False},
        ],
    },
    {
        "name": "linux-default-inspection",
        "description": "Linux 主机标准巡检快照 (网络、磁盘与服务状态)",
        "target_platform": "linux",
        "is_builtin": True,
        "commands": [
            {"command": "ip a && ip route", "timeout_sec": 15, "is_critical": True},
            {"command": "df -h", "timeout_sec": 10, "is_critical": True},
            {"command": "systemctl list-units --type=service --state=running", "timeout_sec": 15, "is_critical": False},
        ],
    },
]


def get_builtin_profiles() -> list[dict[str, Any]]:
    """Return immutable copies of built-in inspection profiles."""
    return [dict(p) for p in BUILTIN_PROFILES]


def get_builtin_profile_by_name(name: str) -> dict[str, Any] | None:
    """Lookup a built-in profile by exact name."""
    for p in BUILTIN_PROFILES:
        if p["name"] == name:
            return dict(p)
    return None
