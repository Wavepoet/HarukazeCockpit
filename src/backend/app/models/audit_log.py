"""Command execution and security audit log model."""

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class CommandAuditLog(Base, TimestampMixin):
    """Command execution record and security audit trail."""

    __tablename__ = "command_audit_logs"

    trace_id: Mapped[str | None] = mapped_column(
        String(128),
        index=True,
        nullable=True,
        comment="Temporal workflow execution ID or distributed trace ID",
    )
    device_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("device_assets.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
        comment="Associated device asset foreign key",
    )
    session_id: Mapped[str | None] = mapped_column(
        String(64),
        ForeignKey("chat_sessions.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
        comment="Associated chat session ID if initiated or evaluated in chat",
    )
    operator: Mapped[str] = mapped_column(
        String(64),
        index=True,
        nullable=False,
        comment="Operator username or Agent persona (e.g. Agent-Server, admin)",
    )
    command: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Executed command line string",
    )
    matched_rule_id: Mapped[str | None] = mapped_column(
        String(64),
        index=True,
        nullable=True,
        comment="Matched security rule ID if triggered (e.g. CMD-LNX-001)",
    )
    judgment_action: Mapped[str] = mapped_column(
        String(32),
        default="ALLOW",
        nullable=False,
        comment="Rule decision action: ALLOW, BLOCK, REQUIRE_APPROVAL",
    )
    exit_code: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Command exit status code (0 for success)",
    )
    duration_ms: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Execution duration in milliseconds",
    )
    log_file_path: Mapped[str | None] = mapped_column(
        String(512),
        nullable=True,
        comment="Saved file path of full raw PTY output under data/logs/",
    )
    output_snippet: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Initial/preview snippet of stdout or error output",
    )

    # Optional relationship back to DeviceAsset
    device = relationship("DeviceAsset", foreign_keys=[device_id], lazy="selectin")

    def __repr__(self) -> str:
        return f"<CommandAuditLog(id={self.id}, operator='{self.operator}', exit_code={self.exit_code})>"
