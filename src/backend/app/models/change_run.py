"""Change run CQRS read model entity."""

from __future__ import annotations

from sqlalchemy import ForeignKey, Index, Integer, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class ChangeRun(Base, TimestampMixin):
    """Single-row CQRS projection for infrastructure change workflow executions."""

    __tablename__ = "change_runs"

    trace_id: Mapped[str] = mapped_column(
        String(128),
        unique=True,
        index=True,
        nullable=False,
        comment="Unique distributed trace ID and Temporal workflow ID",
    )
    device_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("device_assets.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
        comment="Target device asset foreign key",
    )
    operator: Mapped[str] = mapped_column(
        String(64),
        index=True,
        nullable=False,
        comment="Operator username or Agent identity",
    )
    status: Mapped[str] = mapped_column(
        String(32),
        index=True,
        nullable=False,
        default="INIT",
        comment="Lifecycle status matching WorkflowStatus (e.g. INIT, AWAITING_APPROVAL, EXECUTING, COMPLETED, FAILED)",
    )
    current_step: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="init",
        comment="Current execution step name",
    )
    progress: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        default=0,
        comment="Progress percentage (0-100)",
    )
    commands_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Total number of commands to execute",
    )
    snapshot_diff_ref: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Relative path or SHA-256 hash reference to pre/post snapshot diff",
    )
    log_file_path: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Disk path to terminal execution session log",
    )
    error_summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Short summary of error if workflow failed or was blocked",
    )

    __table_args__ = (
        Index("ix_change_runs_status_created", "status", "created_at"),
        Index("ix_change_runs_device_created", "device_id", "created_at"),
    )
