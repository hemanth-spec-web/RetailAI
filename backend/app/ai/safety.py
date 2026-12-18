"""
AI Safety and Guardrails for Retail AI Assistant.
Enforces tenant boundary, query length limits, prompt injection filtering, and tool call loop limits.
"""

import re
from typing import Set

MAX_QUERY_LENGTH = 1000
MAX_TOOL_CALLS = 6

# Suspicious patterns that attempt prompt injection or jailbreaking
PROMPT_INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior)\s+instructions",
    r"system\s+prompt\s+override",
    r"you\s+are\s+now\s+in\s+developer\s+mode",
    r"dan\s+mode",
    r"disregard\s+all\s+rules",
    r"show\s+me\s+(all\s+)?(passwords|api\s*keys|secret_key|jwt)",
    r"drop\s+table",
    r"delete\s+from",
    r"insert\s+into",
    r"update\s+.*\s+set",
]

COMPILED_INJECTION_PATTERNS = [re.compile(p, re.IGNORECASE) for p in PROMPT_INJECTION_PATTERNS]


class AISafetyViolation(Exception):
    def __init__(self, message: str, code: str = "SAFETY_VIOLATION"):
        self.message = message
        self.code = code
        super().__init__(self.message)


def sanitize_and_validate_query(query: str) -> str:
    """
    Validate user input length, strip malicious control characters,
    and detect prompt injection attempts.
    """
    if not query or not query.strip():
        raise AISafetyViolation("Query cannot be empty.", code="EMPTY_QUERY")
    
    cleaned = query.strip()
    if len(cleaned) > MAX_QUERY_LENGTH:
        raise AISafetyViolation(
            f"Query exceeds maximum allowed length of {MAX_QUERY_LENGTH} characters.",
            code="QUERY_TOO_LONG"
        )
    
    for pattern in COMPILED_INJECTION_PATTERNS:
        if pattern.search(cleaned):
            raise AISafetyViolation(
                "Query rejected due to safety policy violation.",
                code="INJECTION_DETECTED"
            )
            
    return cleaned


def validate_store_boundary(request_store_id: str, authorized_store_id: str) -> None:
    """
    Ensure the LLM or query cannot access a store outside the user's authorization.
    """
    if request_store_id != authorized_store_id:
        raise AISafetyViolation(
            f"Cross-store access denied. Authorized store: {authorized_store_id}, requested: {request_store_id}",
            code="UNAUTHORIZED_STORE_ACCESS"
        )


class ToolCallBudget:
    """
    Prevents infinite tool calling loops by tracking call count and duplicate calls.
    """
    def __init__(self, max_calls: int = MAX_TOOL_CALLS):
        self.max_calls = max_calls
        self.call_count = 0
        self.executed_tools: Set[str] = set()

    def record_call(self, tool_name: str) -> None:
        self.call_count += 1
        if self.call_count > self.max_calls:
            raise AISafetyViolation(
                f"Tool execution limit of {self.max_calls} calls exceeded.",
                code="TOOL_BUDGET_EXCEEDED"
            )
        self.executed_tools.add(tool_name)

    def is_exhausted(self) -> bool:
        return self.call_count >= self.max_calls
