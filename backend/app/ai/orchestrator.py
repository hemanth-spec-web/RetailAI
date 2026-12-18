"""
Orchestrator for the Retail AI Business Assistant.
Coordinates safety validation, multi-step tool execution, grounded evidence compilation, LLM synthesis, and conversation state persistence.
"""

import uuid
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.models import Conversation, ConversationMessage, Store
from app.ai.schemas import (
    AIChatMessageResponse,
    EvidenceItem,
    ActionSuggestion
)
from app.ai.safety import sanitize_and_validate_query, ToolCallBudget
from app.ai.tool_registry import select_tools_by_intent, dispatch_tool
from app.ai.grounding import compile_evidence, extract_action_suggestions
from app.ai.prompts import RETAIL_STORE_MANAGER_SYSTEM_PROMPT, GROUNDING_SYNTHESIS_PROMPT_TEMPLATE
from app.ai.provider import get_llm_provider, GeminiProvider

logger = logging.getLogger(__name__)


class AIBusinessAssistantOrchestrator:
    """
    Main pipeline orchestrator for grounded Retail AI conversations.
    """

    async def process_message(
        self,
        user_id: str,
        org_id: str,
        store_id: str,
        message: str,
        conversation_id: Optional[str],
        db: AsyncSession
    ) -> AIChatMessageResponse:
        # 1. Safety & Guardrail Validation
        clean_query = sanitize_and_validate_query(message)

        # 2. Get or create conversation entity
        conversation = None
        if conversation_id:
            query = select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.store_id == store_id,
                Conversation.org_id == org_id
            )
            res = await db.execute(query)
            conversation = res.scalar_one_or_none()

        if not conversation:
            conv_id = conversation_id or str(uuid.uuid4())
            title = clean_query[:40] + ("..." if len(clean_query) > 40 else "")
            conversation = Conversation(
                id=conv_id,
                org_id=org_id,
                store_id=store_id,
                user_id=user_id,
                title=title,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc)
            )
            db.add(conversation)
            await db.flush()

        # Retrieve store details for prompt scoping
        store_query = select(Store).where(Store.id == store_id)
        store_res = await db.execute(store_query)
        store_obj = store_res.scalar_one_or_none()
        store_name = store_obj.name if store_obj else "Store 001"

        # 3. Tool Selection & Execution
        budget = ToolCallBudget(max_calls=6)
        tool_names = select_tools_by_intent(clean_query)
        tool_results: List[Dict[str, Any]] = []
        executed_tools: List[str] = []

        for t_name in tool_names:
            if budget.is_exhausted():
                break
            budget.record_call(t_name)
            result = await dispatch_tool(tool_name=t_name, params={}, store_id=store_id, db=db)
            tool_results.append(result)
            executed_tools.append(t_name)

        # 4. Grounding & Evidence Compilation
        evidence_items, evidence_context = compile_evidence(tool_results)
        recommendations = extract_action_suggestions(tool_results)

        # 5. LLM Synthesis
        provider = get_llm_provider()
        provider_name = "gemini-1.5-flash" if isinstance(provider, GeminiProvider) else "grounded-synthesizer"

        synthesis_prompt = GROUNDING_SYNTHESIS_PROMPT_TEMPLATE.format(
            question=clean_query,
            store_id=store_id,
            store_name=store_name,
            evidence_context=evidence_context
        )

        try:
            answer_text = await provider.generate_response(
                system_prompt=RETAIL_STORE_MANAGER_SYSTEM_PROMPT,
                user_prompt=synthesis_prompt,
                temperature=0.2,
                max_tokens=1000
            )
        except Exception as e:
            logger.error(f"Error during LLM synthesis: {e}", exc_info=True)
            answer_text = f"Analyzed store data for {store_name}:\n\n{evidence_context}"

        # 6. Persist User and Assistant Messages
        user_msg = ConversationMessage(
            id=str(uuid.uuid4()),
            conversation_id=conversation.id,
            role="user",
            content=clean_query,
            created_at=datetime.now(timezone.utc)
        )
        db.add(user_msg)

        assistant_msg_id = str(uuid.uuid4())
        assistant_msg = ConversationMessage(
            id=assistant_msg_id,
            conversation_id=conversation.id,
            role="assistant",
            content=answer_text,
            evidence_json=[e.model_dump() for e in evidence_items],
            recommendations_json=[r.model_dump() for r in recommendations],
            tools_used=executed_tools,
            provider_used=provider_name,
            created_at=datetime.now(timezone.utc)
        )
        db.add(assistant_msg)

        conversation.updated_at = datetime.now(timezone.utc)
        await db.commit()

        # 7. Construct Response
        return AIChatMessageResponse(
            conversation_id=conversation.id,
            message_id=assistant_msg_id,
            answer=answer_text,
            evidence=evidence_items,
            recommendations=recommendations,
            tools_used=executed_tools,
            provider_used=provider_name,
            confidence_score=0.95 if evidence_items else 0.80
        )


orchestrator = AIBusinessAssistantOrchestrator()
