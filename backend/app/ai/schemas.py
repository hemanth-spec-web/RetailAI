from pydantic import BaseModel, Field
from typing import List, Optional, Any, Dict

class EvidenceItem(BaseModel):
    source: str = Field(..., description="Tool or database source that provided the data")
    metric: str = Field(..., description="Name of the measured metric")
    value: Any = Field(..., description="Observed value or stat")
    period: Optional[str] = Field("today", description="Time window of measurement")
    timestamp: Optional[str] = None

class ActionSuggestion(BaseModel):
    title: str = Field(..., description="Short action summary")
    problem: str = Field(..., description="Underlying bottleneck or opportunity")
    category: str = Field("operations", description="Category: operations | inventory | queue | pricing")
    severity: str = Field("medium", description="critical | high | medium | low")
    recommended_action: str = Field(..., description="Specific operational step to execute")

class AIChatMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000, description="User question or prompt")
    conversation_id: Optional[str] = Field(None, description="Optional conversation UUID to continue context")

class AIChatMessageResponse(BaseModel):
    conversation_id: str
    message_id: str
    answer: str
    evidence: List[EvidenceItem] = []
    recommendations: List[ActionSuggestion] = []
    tools_used: List[str] = []
    provider_used: str = "gemini"
    confidence_score: float = 0.95

class ConversationSummary(BaseModel):
    id: str
    title: str
    store_id: str
    created_at: str
    updated_at: str
    message_count: int

class ConversationDetail(BaseModel):
    id: str
    title: str
    store_id: str
    created_at: str
    messages: List[Dict[str, Any]]
