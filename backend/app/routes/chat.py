"""Chat route."""

import logging
import uuid
from fastapi import APIRouter, HTTPException
from pydantic import ValidationError

from app.schemas.chat_schema import ChatRequest, ChatResponse
from app.services.retriever import retrieve
from app.services.llm_service import generate_answer
from app.services.conversation_memory import resolve_followup, add_turn

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    """Handle chat question with retrieval + grounded generation."""
    try:
        question = request.question.strip()
        if not question:
            raise HTTPException(status_code=400, detail="Question cannot be empty")

        conversation_id = request.conversation_id or str(uuid.uuid4())
        standalone = resolve_followup(question, conversation_id)

        try:
            retrieved = retrieve(standalone)
        except Exception as e:
            logger.error(f"Retrieval failed: {e}")
            raise HTTPException(status_code=500, detail="Retrieval service unavailable")

        try:
            result = generate_answer(standalone, retrieved)
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            raise HTTPException(status_code=500, detail="Answer generation failed")

        add_turn(conversation_id, question, result["answer"])

        from app.schemas.chat_schema import SourceReference
        sources = [SourceReference(**s) for s in result["sources"]]

        return ChatResponse(
            answer=result["answer"],
            sources=sources,
            grounded=result["grounded"],
        )
    except HTTPException:
        raise
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error in chat: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")