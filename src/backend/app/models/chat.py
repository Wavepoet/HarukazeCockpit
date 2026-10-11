"""Declarative database models for AI Chat Sessions and Sequential Messages."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.db.base import Base


class ChatSession(Base):
    """Conversation container holding session metadata, settings, and turns."""

    __tablename__ = "chat_sessions"

    id: Mapped[str] = mapped_column(
        String(64),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        index=True,
        comment="Unique session UUID string",
    )
    title: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        default="新会话",
        comment="Session display title, auto-extracted from initial query or customized by operator",
    )
    agent_mode: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default="single",
        comment="Agent architecture mode: 'single' (Unified SRE) or 'dual' (Network / Server Specialists)",
    )
    target_device_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("device_assets.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Optional device asset constraint foreign key",
    )
    summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Compressed historical summary for long-running context injection",
    )
    message_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Total message turn counter in this session",
    )
    is_archived: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Archival flag",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
        comment="Creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
        index=True,
        comment="Last activity timestamp",
    )

    # Relationships
    messages: Mapped[list[ChatMessage]] = relationship(
        "ChatMessage",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="ChatMessage.sequence",
        lazy="selectin",
    )
    device = relationship("DeviceAsset", foreign_keys=[target_device_id], lazy="selectin")

    def __repr__(self) -> str:
        return f"<ChatSession(id='{self.id}', title='{self.title}', messages={self.message_count})>"


class ChatMessage(Base):
    """Sequential conversational turn entity."""

    __tablename__ = "chat_messages"

    id: Mapped[str] = mapped_column(
        String(64),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        index=True,
        comment="Unique message UUID string",
    )
    session_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("chat_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Foreign key referencing parent chat_sessions.id",
    )
    sequence: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        comment="Sequential 1-based order within the session",
    )
    role: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        comment="Message author role: 'user', 'assistant', 'system'",
    )
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="",
        comment="Markdown-formatted message text",
    )
    reasoning_content: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Chain-of-thought or reasoning text if provided by model",
    )
    extra_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        JSON,
        nullable=True,
        default=dict,
        comment="Extra attributes: agentType, agentName, targetDevice, codeBlock, gate",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
        comment="Timestamp when message was generated",
    )

    # Relationship
    session: Mapped[ChatSession] = relationship("ChatSession", back_populates="messages")

    __table_args__ = (
        Index("ix_chat_messages_session_seq", "session_id", "sequence"),
    )

    def __repr__(self) -> str:
        return f"<ChatMessage(id='{self.id}', session_id='{self.session_id}', role='{self.role}', seq={self.sequence})>"
