from app.config import settings
from app.routes import chat as chat_route
from app.schemas.chat_schema import ChatRequest
from app.services.llm_service import FALLBACK_MODELS, LLMUnavailableError


def test_fallback_models_are_individual_names():
    assert FALLBACK_MODELS == [
        settings.LLM_MODEL,
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemini-3.6-flash",
        "gemini-3.8-flash",
        "gemini-2.5-flash-lite",
    ]


def test_chat_returns_ungrounded_answer_when_all_models_fail(monkeypatch):
    monkeypatch.setattr(chat_route, "resolve_followup", lambda question, _conversation_id: question)
    monkeypatch.setattr(
        chat_route,
        "retrieve",
        lambda _question: [{
            "score": 0.2,
            "text": "Personal loan processing fee information.",
            "metadata": {"source": "fees.pdf"},
        }],
    )

    def fail_generation(_question, _retrieved):
        raise LLMUnavailableError("All fallback models failed")

    monkeypatch.setattr(chat_route, "generate_answer", fail_generation)

    response = chat_route.chat(ChatRequest(
        question="What is the personal loan fee?",
        conversation_id="test-conversation",
    ))

    assert response.grounded is False
    assert response.sources == []
    assert response.confidence == 0.0
    assert "temporarily unavailable" in response.answer
