"""Pydantic schemas for chat API."""

from pydantic import BaseModel, Field
from typing import List, Optional


class SourceReference(BaseModel):
    """Source reference for an answer."""
    document: str = Field(..., description="Source filename (e.g. sample_5.pdf)")
    section: Optional[str] = Field(default=None, description="Section name or None")
    page: Optional[int] = Field(default=None, description="Page number or None")


class ChatRequest(BaseModel):
    """Chat request payload."""
    question: str = Field(..., min_length=1, description="User question")
    conversation_id: Optional[str] = Field(default=None, description="Conversation id for follow-up resolution")


class ChatResponse(BaseModel):
    """Chat response payload."""
    answer: str
    sources: List[SourceReference]
    grounded: bool
    confidence: float = Field(default=0.0, description="Confidence score 0.0-1.0")