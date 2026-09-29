"""Inspection profiles and device state snapshot models."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.device import DeviceAsset


class InspectionProfile(Base, TimestampMixin):
    """User-definable or pre-seeded inspection command set."""

    __tablename__ = "inspection_profiles"

    name: Mapped[str] = mapped_column(
        String(128),
        unique=True,
        index=True,
        nullable=False,
        comment="Unique profile name (e.g. cisco-default-inspection)",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Profile description and operational scope",
    )
    target_platform: Mapped[str] = mapped_column(
        String(64),
        index=True,
        default="generic",
        nullable=False,
        comment="Recommended platform target (e.g. cisco, huawei, linux)",
    )
    is_builtin: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="Whether this profile is a protected built-in baseline",
    )
    commands: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
        comment="Ordered list of command specifications with timeout and criticality",
    )

    def __repr__(self) -> str:
        return f"<InspectionProfile(id={self.id}, name='{self.name}', builtin={self.is_builtin}, commands={len(self.commands)})>"


class DeviceSnapshot(Base, TimestampMixin):
    """Persisted snapshot metadata and integrity record."""

    __tablename__ = "device_snapshots"

    trace_id: Mapped[str] = mapped_column(
        String(128),
        index=True,
        nullable=False,
        comment="Temporal workflow execution ID or task run ID",
    )
    device_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("device_assets.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
        comment="Associated target device asset ID",
    )
    phase: Mapped[str] = mapped_column(
        String(32),
        index=True,
        nullable=False,
        comment="Snapshot phase: PRE_CHECK or POST_CHECK",
    )
    profile_name: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        comment="Inspection profile name used for capture",
    )
    command: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Specific CLI inspection command executed",
    )
    sha256_hash: Mapped[str] = mapped_column(
        String(64),
        index=True,
        nullable=False,
        comment="SHA-256 digest of clean captured output",
    )
    file_path: Mapped[str] = mapped_column(
        String(512),
        nullable=False,
        comment="Filesystem path to saved snapshot under data/snapshots/",
    )
    structured_data: Mapped[dict[str, Any] | list[Any] | None] = mapped_column(
        JSON,
        nullable=True,
        comment="Structured parsed data if processed by sandbox parsers",
    )

    device: Mapped[DeviceAsset] = relationship(
        "DeviceAsset",
        foreign_keys=[device_id],
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<DeviceSnapshot(id={self.id}, trace_id='{self.trace_id}', device_id={self.device_id}, phase='{self.phase}', hash='{self.sha256_hash[:8]}')>"
