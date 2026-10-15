"""Device asset database model."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.inspection import InspectionProfile


class DeviceAsset(Base, TimestampMixin):
    """Managed host or network equipment asset."""

    __tablename__ = "device_assets"

    name: Mapped[str] = mapped_column(
        String(128),
        unique=True,
        index=True,
        nullable=False,
        comment="Unique device name or alias",
    )
    ip_address: Mapped[str] = mapped_column(
        String(64),
        index=True,
        nullable=False,
        comment="IPv4 or IPv6 management address",
    )
    port: Mapped[int] = mapped_column(
        Integer,
        default=22,
        nullable=False,
        comment="Management port (SSH/NETCONF)",
    )
    category: Mapped[str] = mapped_column(
        String(32),
        index=True,
        default="server",
        nullable=False,
        comment="Asset category: server or network",
    )
    protocol: Mapped[str] = mapped_column(
        String(32),
        index=True,
        default="ssh",
        nullable=False,
        comment="Connection protocol: ssh, netconf, restconf, vendor_api, telnet, snmp",
    )
    platform: Mapped[str] = mapped_column(
        String(64),
        index=True,
        nullable=False,
        comment="Platform/OS: ubuntu, debian, cisco_ios, huawei_vrp, etc.",
    )
    auth_type: Mapped[str] = mapped_column(
        String(32),
        default="private_key",
        nullable=False,
        comment="Authentication method: password, private_key, or vault_token",
    )
    credential_ref: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Path reference in OpenBao vault (e.g. secret/devices/node-01)",
    )
    status: Mapped[str] = mapped_column(
        String(32),
        default="offline",
        index=True,
        nullable=False,
        comment="Status: online, offline, unreachable, maintenance",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Optional human-readable notes",
    )
    extra_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        JSON,
        nullable=True,
        default=dict,
        comment="Extended custom attributes or labels",
    )
    encrypted_credentials: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Local AES-256-GCM encrypted backup of credentials for self-healing",
    )
    inspection_profile_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("inspection_profiles.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Associated inspection profile ID (null to skip snapshot inspection)",
    )

    inspection_profile: Mapped[InspectionProfile | None] = relationship(
        "InspectionProfile",
        foreign_keys=[inspection_profile_id],
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<DeviceAsset(id={self.id}, name='{self.name}', ip='{self.ip_address}:{self.port}', protocol='{self.protocol}')>"

