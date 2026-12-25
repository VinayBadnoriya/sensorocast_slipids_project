"""In-memory conversation memory for follow-up resolution."""

import logging
from typing import Dict, List, Optional
logger = logging.getLogger(__name__)

_store: Dict[str, List[dict]] = {}


def get_history(conversation_id: str) -> List[dict]:
    """Get conversation history."""
    return _store.get(conversation_id, [])


def add_turn(conversation_id: str, question: str, answer: str) -> None:
    """Add a turn to history."""
    _store.setdefault(conversation_id, []).append({"question": question, "answer": answer})


def resolve_followup(question: str, conversation_id: Optional[str]) -> str:
    """Resolve a follow-up into a standalone query using history (never facts)."""
    if not conversation_id:
        return question
    history = get_history(conversation_id)
    if not history:
        return question
    last = history[-1]
    # Simple heuristic: prepend last question context
    if len(question.split()) < 6:
        return f"{last['question']} {question}"
    return question