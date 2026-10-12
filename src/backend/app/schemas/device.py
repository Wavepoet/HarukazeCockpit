"""Pydantic schemas for device assets and execution proxy."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DeviceCredentialsInput(BaseModel):
    """Write-only credentials payload stored strictly in OpenBao Vault."""

    model_config = ConfigDict(extra="ignore")

    username: str = Field(default="root", description="Login username")
    password: str | None = Field(default=None, description="SSH or management password (write-only)")
    private_key: str | None = Field(default=None, description="SSH private key in PEM format (write-only)")
    enable_password: str | None = Field(default=None, description="Enable / privilege escalation secret (write-only)")
    token: str | None = Field(default=None, description="Bearer token or API token (write-only)")
    api_key: str | None = Field(default=None, description="API key (write-only)")
    community: str | None = Field(default=None, description="SNMP community string (write-only)")


class DeviceCreateRequest(BaseModel):
    """Payload to register a new device asset."""

    name: str = Field(..., min_length=1, max_length=128, description="Unique device name")
    ip_address: str = Field(..., min_length=1, max_length=64, description="Management IP address")
    port: int = Field(default=22, ge=1, le=65535, description="SSH / management port")
    category: str = Field(default="server", description="Asset category: server or network")
    protocol: str = Field(default="ssh", description="Connection protocol: ssh, netconf, restconf, vendor_api, telnet, snmp")
    platform: str = Field(default="linux", description="OS / dialect: ubuntu, cisco_ios, huawei_vrp, etc.")
    auth_type: str = Field(default="private_key", description="Authentication type: password, private_key, or vault_token")
    credential_ref: str | None = Field(default=None, description="Existing OpenBao vault path reference")
    credentials: DeviceCredentialsInput | None = Field(default=None, description="Credentials to write into OpenBao")
    description: str | None = Field(default=None, description="Optional description")
    protocol_options: dict[str, Any] = Field(default_factory=dict, description="Protocol-specific options")
    extra_metadata: dict[str, Any] = Field(default_factory=dict, description="Custom labels or attributes")


class DeviceUpdateRequest(BaseModel):
    """Payload to update an existing device asset."""

    name: str | None = Field(default=None, min_length=1, max_length=128, description="Updated device name")
    ip_address: str | None = Field(default=None, min_length=1, max_length=64, description="Updated IP address")
    port: int | None = Field(default=None, ge=1, le=65535, description="Updated port")
    category: str | None = Field(default=None, description="Asset category: server or network")
    protocol: str | None = Field(default=None, description="Connection protocol: ssh, netconf, restconf, vendor_api, telnet, snmp")
    platform: str | None = Field(default=None, description="OS / dialect: ubuntu, cisco_ios, huawei_vrp, etc.")
    auth_type: str | None = Field(default=None, description="Authentication type: password, private_key, or vault_token")
    credential_ref: str | None = Field(default=None, description="Existing OpenBao vault path reference")
    credentials: DeviceCredentialsInput | None = Field(default=None, description="Credentials to write into OpenBao")
    status: str | None = Field(default=None, description="Status: online, offline, maintenance")
    description: str | None = Field(default=None, description="Optional description")
    protocol_options: dict[str, Any] | None = Field(default=None, description="Protocol-specific options")
    extra_metadata: dict[str, Any] | None = Field(default=None, description="Custom labels or attributes (tags, collector_template)")



class DeviceResponse(BaseModel):
    """Public device representation. Sensitive passwords and keys are strictly excluded."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    ip_address: str
    port: int
    category: str
    protocol: str = "ssh"
    platform: str
    auth_type: str
    credential_ref: str
    status: str
    description: str | None = None
    extra_metadata: dict[str, Any] | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class DevicePageResponse(BaseModel):
    """Paginated list of device assets."""

    items: list[DeviceResponse]
    total: int
    limit: int
    offset: int


class DeviceExecuteRequest(BaseModel):
    """Payload to dispatch command on remote device asset."""

    command: str = Field(..., min_length=1, description="Command to execute")
    operator: str = Field(default="admin", description="Operator identity or Agent persona")
    trace_id: str | None = Field(default=None, description="Distributed trace or Temporal workflow ID")
    timeout: float | None = Field(default=30.0, ge=1.0, le=600.0, description="Execution timeout in seconds")


class DeviceExecuteResponse(BaseModel):
    """Result of command execution on remote asset."""

    status: str
    stdout: str
    stderr: str
    exit_code: int
    duration_ms: float
    raw_log_path: str | None = None
    matched_rule_id: str | None = None
