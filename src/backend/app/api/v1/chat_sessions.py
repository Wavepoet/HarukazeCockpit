"""REST API controllers for managing persistent AI Chat Sessions and message history."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.schemas.chat import (
    ChatMessageResponse,
    ChatSessionCreateRequest,
    ChatSessionDetailResponse,
    ChatSessionPageResponse,
    ChatSessionSummaryResponse,
    ChatSessionUpdateRequest,
)
from app.services.conversation_service import ConversationService

router = APIRouter(prefix="/agent/sessions", tags=["agent-sessions"])


def get_conversation_service() -> ConversationService:
    """Dependency injector for ConversationService."""
    return ConversationService()


@router.get(
    "",
    response_model=ChatSessionPageResponse,
    summary="List persistent chat sessions",
)
async def list_chat_sessions(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    service: Annotated[ConversationService, Depends(get_conversation_service)],
    limit: int = Query(50, ge=1, le=200, description="Items per page"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    include_archived: bool = Query(False, description="Whether to include archived sessions"),
) -> ChatSessionPageResponse:
    """Retrieve chronological list of active chat sessions."""
    sessions, total = await service.list_sessions(
        session=session,
        limit=limit,
        offset=offset,
        include_archived=include_archived,
    )
    items = [ChatSessionSummaryResponse.model_validate(s) for s in sessions]
    return ChatSessionPageResponse(items=items, total=total, limit=limit, offset=offset)


@router.post(
    "",
    response_model=ChatSessionSummaryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new chat session container",
)
async def create_chat_session(
    payload: ChatSessionCreateRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> ChatSessionSummaryResponse:
    """Create a new conversational container."""
    new_sess = await service.create_session(
        session=session,
        title=payload.title,
        agent_mode=payload.agent_mode,
        target_device_id=payload.target_device_id,
    )
    return ChatSessionSummaryResponse.model_validate(new_sess)


@router.get(
    "/{session_id}",
    response_model=ChatSessionDetailResponse,
    summary="Get chat session details and message turns",
)
async def get_chat_session(
    session_id: str,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> ChatSessionDetailResponse:
    """Retrieve session metadata and chronological messages."""
    chat_sess = await service.get_session(session, session_id)
    if not chat_sess:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chat session '{session_id}' not found",
        )
    return ChatSessionDetailResponse.model_validate(chat_sess)


@router.patch(
    "/{session_id}",
    response_model=ChatSessionSummaryResponse,
    summary="Update session title or archival status",
)
async def update_chat_session(
    session_id: str,
    payload: ChatSessionUpdateRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> ChatSessionSummaryResponse:
    """Rename or archive a chat session."""
    updated = await service.update_session(
        session=session,
        session_id=session_id,
        title=payload.title,
        is_archived=payload.is_archived,
    )
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chat session '{session_id}' not found",
        )
    return ChatSessionSummaryResponse.model_validate(updated)


@router.delete(
    "/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a chat session and cascade messages",
)
async def delete_chat_session(
    session_id: str,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> None:
    """Delete session and cascade delete all its messages."""
    success = await service.delete_session(session, session_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chat session '{session_id}' not found",
        )
