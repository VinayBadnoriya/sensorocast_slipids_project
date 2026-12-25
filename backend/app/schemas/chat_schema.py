"""Pydantic schemas for chat API."""

from pydantic import BaseModel, Field
from typing import List, Optional


class ChatRequest(BaseModel):
    """Chat request payload."""
    question: str = Field(..., min_length=1, description="User question")
    conversation_id: Optional[str] = Field(default=None, description="Conversation id for follow-up resolution")


class SourceReference(BaseModel):
    """Source reference for an answer."""
    source: str
    page: int
    category: str
    distance: float


class ChatResponse(BaseModel):
    """Chat response payload."""
    answer: str
    sources: List[SourceReference]
    grounded: bool