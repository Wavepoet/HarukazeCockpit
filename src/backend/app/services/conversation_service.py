"""Business service managing persistent chat sessions, context assembly, and turn records."""

from __future__ import annotations

import logging
import re
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.chat import ChatMessage, ChatSession

logger = logging.getLogger(__name__)


class ConversationService:
    """Manages chat session lifecycle, titling, context slicing, and turn persistence."""

    @staticmethod
    def extract_title_from_query(query: str, max_length: int = 16) -> str:
        """Derive a clean, concise session title from the operator's initial question."""
        cleaned = re.sub(r"[#*_`~>\\r\\n]+", " ", query).strip()
        # Remove common introductory filler words in Chinese and English
        cleaned = re.sub(
            r"^(请问|帮我|麻烦|请|帮看一下|请检查|可以帮我|hi|hello|please|could you)\s*",
            "",
            cleaned,
            flags=re.IGNORECASE,
        ).strip()

        if not cleaned:
            return "新运维会话"

        if len(cleaned) <= max_length:
            return cleaned
        return cleaned[:max_length].rstrip("，。！？,!? ")

    async def list_sessions(
        self,
        session: AsyncSession,
        limit: int = 50,
        offset: int = 0,
        include_archived: bool = False,
    ) -> tuple[list[ChatSession], int]:
        """Retrieve paginated list of chat sessions ordered by latest activity."""
        base_query = select(ChatSession)
        if not include_archived:
            base_query = base_query.where(ChatSession.is_archived.is_(False))

        # Count total
        count_stmt = select(func.count()).select_from(base_query.subquery())
        total = (await session.execute(count_stmt)).scalar() or 0

        # Query items
        items_stmt = (
            base_query.order_by(ChatSession.updated_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await session.execute(items_stmt)
        sessions = list(result.scalars().all())
        return sessions, total

    async def get_session(
        self,
        session: AsyncSession,
        session_id: str,
    ) -> ChatSession | None:
        """Retrieve full session detail with chronological messages."""
        stmt = (
            select(ChatSession)
            .where(ChatSession.id == session_id)
            .options(selectinload(ChatSession.messages))
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_session(
        self,
        session: AsyncSession,
        title: str | None = None,
        agent_mode: str = "single",
        target_device_id: int | None = None,
    ) -> ChatSession:
        """Explicitly create and persist a new chat session."""
        chat_sess = ChatSession(
            id=str(uuid.uuid4()),
            title=title.strip() if title and title.strip() else "新会话",
            agent_mode=agent_mode,
            target_device_id=target_device_id,
            message_count=0,
            is_archived=False,
        )
        session.add(chat_sess)
        await session.commit()
        await session.refresh(chat_sess)
        return chat_sess

    async def update_session(
        self,
        session: AsyncSession,
        session_id: str,
        title: str | None = None,
        is_archived: bool | None = None,
    ) -> ChatSession | None:
        """Update session title or archival status."""
        chat_sess = await self.get_session(session, session_id)
        if not chat_sess:
            return None

        if title is not None:
            clean_title = title.strip()
            if clean_title:
                chat_sess.title = clean_title
        if is_archived is not None:
            chat_sess.is_archived = is_archived

        chat_sess.updated_at = datetime.now(UTC)
        await session.commit()
        await session.refresh(chat_sess)
        return chat_sess

    async def delete_session(
        self,
        session: AsyncSession,
        session_id: str,
    ) -> bool:
        """Delete a chat session and cascade delete all messages."""
        chat_sess = await self.get_session(session, session_id)
        if not chat_sess:
            return False

        await session.delete(chat_sess)
        await session.commit()
        return True

    async def get_or_create_session_for_chat(
        self,
        session: AsyncSession,
        session_id: str | None,
        initial_message: str,
        agent_mode: str = "single",
        target_device_id: int | None = None,
    ) -> tuple[ChatSession, bool]:
        """Ensure an active session exists; auto-creates with a derived title if missing."""
        is_new = False
        if session_id:
            existing = await self.get_session(session, session_id)
            if existing:
                return existing, False

        # Create new session
        title = self.extract_title_from_query(initial_message)
        new_sess = ChatSession(
            id=session_id if session_id else str(uuid.uuid4()),
            title=title,
            agent_mode=agent_mode,
            target_device_id=target_device_id,
            message_count=0,
            is_archived=False,
        )
        session.add(new_sess)
        await session.commit()
        await session.refresh(new_sess)
        return new_sess, True

    async def assemble_context_messages(
        self,
        session: AsyncSession,
        session_id: str,
        system_prompt: str,
        current_message: str,
        max_history_turns: int = 10,
    ) -> list[dict[str, str]]:
        """Assemble token-bounded LLM prompt messages from persistent session turns."""
        messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]

        # Fetch recent historical turns
        stmt = (
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.sequence.asc())
        )
        result = await session.execute(stmt)
        history_msgs = list(result.scalars().all())

        # Keep last N turns
        if history_msgs:
            recent_slice = history_msgs[-max_history_turns:]
            for h in recent_slice:
                if h.role in ("user", "assistant") and h.content:
                    messages.append({"role": h.role, "content": h.content})

        # Append current user prompt
        messages.append({"role": "user", "content": current_message})
        return messages

    async def append_conversation_turn(
        self,
        session: AsyncSession,
        session_id: str,
        user_content: str,
        assistant_content: str,
        extra_metadata: dict[str, Any] | None = None,
        reasoning_content: str | None = None,
    ) -> tuple[ChatMessage, ChatMessage]:
        """Persist a complete two-way conversational turn into the database."""
        chat_sess = await self.get_session(session, session_id)
        if not chat_sess:
            # Fallback create session if missing
            chat_sess = ChatSession(
                id=session_id,
                title=self.extract_title_from_query(user_content),
                message_count=0,
            )
            session.add(chat_sess)
            await session.flush()

        current_count = chat_sess.message_count

        user_msg = ChatMessage(
            id=f"msg-u-{uuid.uuid4().hex[:12]}",
            session_id=session_id,
            sequence=current_count + 1,
            role="user",
            content=user_content,
            created_at=datetime.now(UTC),
        )
        session.add(user_msg)

        assistant_msg = ChatMessage(
            id=f"msg-a-{uuid.uuid4().hex[:12]}",
            session_id=session_id,
            sequence=current_count + 2,
            role="assistant",
            content=assistant_content,
            reasoning_content=reasoning_content,
            extra_metadata=extra_metadata or {},
            created_at=datetime.now(UTC),
        )
        session.add(assistant_msg)

        chat_sess.message_count = current_count + 2
        chat_sess.updated_at = datetime.now(UTC)

        # Update title if it was still generic
        if chat_sess.title in ("新会话", "新运维会话") and user_content.strip():
            chat_sess.title = self.extract_title_from_query(user_content)

        await session.commit()
        return user_msg, assistant_msg
