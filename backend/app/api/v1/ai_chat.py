"""
AI Business Assistant API Router.
Provides database-grounded AI conversational endpoints with strict tenant scoping.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.core.database import get_db
from app.core.config import settings
from app.core.rate_limiter import RateLimit
from app.models.models import User, Conversation, ConversationMessage
from app.api.v1.auth import get_current_user, validate_store_access
from app.ai.schemas import (
    AIChatMessageRequest,
    AIChatMessageResponse,
    ConversationSummary,
    ConversationDetail,
)
from app.schemas.schemas import AIChatQuery, AIChatResponse
from app.ai.orchestrator import orchestrator
from app.ai.safety import AISafetyViolation

router = APIRouter(tags=["AI Business Assistant"])


@router.post(
    "/ai-chat/message",
    response_model=AIChatMessageResponse,
    dependencies=[Depends(RateLimit(times=settings.RATE_LIMIT_AI_PER_MIN, seconds=60, scope="ai_chat"))]
)
async def send_chat_message(
    payload: AIChatMessageRequest,
    store_id: Optional[str] = Query(None, description="Optional store ID to scope query"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Primary AI chat endpoint: routes message through safety filter, database telemetry tools,
    and LLM synthesis with full evidence packet and action suggestions.
    """
    authorized_store_id = await validate_store_access(store_id, current_user, db)

    try:
        response = await orchestrator.process_message(
            user_id=current_user.id,
            org_id=current_user.org_id,
            store_id=authorized_store_id,
            message=payload.message,
            conversation_id=payload.conversation_id,
            db=db
        )
        return response
    except AISafetyViolation as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": e.code, "message": str(e)}
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"AI processing failed: {str(e)}"
        )


@router.get("/ai-chat/conversations", response_model=List[ConversationSummary])
async def list_conversations(
    store_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List historical conversations for the authenticated user and authorized store."""
    authorized_store_id = await validate_store_access(store_id, current_user, db)

    query = select(Conversation).where(
        Conversation.org_id == current_user.org_id,
        Conversation.store_id == authorized_store_id
    ).order_by(Conversation.updated_at.desc())

    result = await db.execute(query)
    conversations = result.scalars().all()

    summaries = []
    for conv in conversations:
        # Count messages
        msg_query = select(ConversationMessage).where(ConversationMessage.conversation_id == conv.id)
        msg_res = await db.execute(msg_query)
        msgs = msg_res.scalars().all()

        summaries.append(ConversationSummary(
            id=conv.id,
            title=conv.title,
            store_id=conv.store_id,
            created_at=conv.created_at.isoformat() if conv.created_at else "",
            updated_at=conv.updated_at.isoformat() if conv.updated_at else "",
            message_count=len(msgs)
        ))

    return summaries


@router.get("/ai-chat/conversations/{conversation_id}", response_model=ConversationDetail)
async def get_conversation_detail(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Retrieve full message history for a specific conversation thread."""
    query = select(Conversation).where(
        Conversation.id == conversation_id,
        Conversation.org_id == current_user.org_id
    )
    result = await db.execute(query)
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    await validate_store_access(conversation.store_id, current_user, db)

    msg_query = select(ConversationMessage).where(
        ConversationMessage.conversation_id == conversation.id
    ).order_by(ConversationMessage.created_at.asc())
    msg_res = await db.execute(msg_query)
    messages = msg_res.scalars().all()

    formatted_messages = []
    for m in messages:
        formatted_messages.append({
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "evidence": m.evidence_json or [],
            "recommendations": m.recommendations_json or [],
            "tools_used": m.tools_used or [],
            "provider_used": m.provider_used or "unknown",
            "created_at": m.created_at.isoformat() if m.created_at else ""
        })

    return ConversationDetail(
        id=conversation.id,
        title=conversation.title,
        store_id=conversation.store_id,
        created_at=conversation.created_at.isoformat() if conversation.created_at else "",
        messages=formatted_messages
    )


@router.delete("/ai-chat/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a conversation thread and its message history."""
    query = select(Conversation).where(
        Conversation.id == conversation_id,
        Conversation.org_id == current_user.org_id
    )
    result = await db.execute(query)
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    await validate_store_access(conversation.store_id, current_user, db)

    # Delete messages and conversation
    await db.execute(delete(ConversationMessage).where(ConversationMessage.conversation_id == conversation.id))
    await db.execute(delete(Conversation).where(Conversation.id == conversation.id))
    await db.commit()

    return {"status": "success", "message": "Conversation deleted successfully"}


# Legacy compatibility endpoint
@router.post(
    "/ai-assistant/query",
    response_model=AIChatResponse,
    dependencies=[Depends(RateLimit(times=settings.RATE_LIMIT_AI_PER_MIN, seconds=60, scope="ai_legacy"))]
)
async def query_ai_assistant_legacy(
    query: AIChatQuery,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Legacy backward-compatible endpoint for existing UI integrations."""
    authorized_store_id = await validate_store_access(None, current_user, db)
    
    chat_res = await orchestrator.process_message(
        user_id=current_user.id,
        org_id=current_user.org_id,
        store_id=authorized_store_id,
        message=query.question,
        conversation_id=None,
        db=db
    )

    evidence_dict = {item.metric: item.value for item in chat_res.evidence}
    actions = [r.title for r in chat_res.recommendations]

    return AIChatResponse(
        answer=chat_res.answer,
        confidence=chat_res.confidence_score,
        action_suggestions=actions,
        grounded_metrics=evidence_dict,
        is_simulated_hardware=True
    )
