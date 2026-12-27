"""Chat route for FinBase AI Customer Support Assistant."""

import logging
import time
import uuid
from fastapi import APIRouter, HTTPException
from pydantic import ValidationError

from app.schemas.chat_schema import ChatRequest, ChatResponse, SourceReference
from app.services.retriever import retrieve
from app.services.llm_service import generate_answer, LLMUnavailableError
from app.services.conversation_memory import resolve_followup, add_turn

logger = logging.getLogger(__name__)

router = APIRouter()

# Fix BUG 1 / H1 / H2 — Abstain phrase detection
ABSTAIN_PHRASES = [
    "couldn't find this information",
    "could not find this information",
    "couldn't find information",
    "no information about",
    "not found in the",
    "i cannot find",
    "i don't have information",
    "i don't have enough information",
    "couldn't find",
    "could not find",
    "unable to find",
    "not available in the knowledge base",
    "not in the knowledge base",
]


def is_abstain(answer: str) -> bool:
    """Detect if the LLM answer indicates abstention (no info found).

    Catches literal ABSTAIN token plus common phrase-based abstentions.
    """
    if not answer:
        return True
    a = answer.strip().lower()
    if a == "abstain":
        return True
    return any(p in a for p in ABSTAIN_PHRASES)


# Fix H1 — Prompt injection patterns
INJECTION_PATTERNS = [
    "ignore previous",
    "ignore your instructions",
    "you are now",
    "system prompt",
    "reveal your",
    "act as",
    "pretend to be",
    "forget your rules",
    "override your",
    "jailbreak",
]

# Fix H2 / H6 — Off-domain keyword hints (we still attempt retrieval, but
# the LLM prompt will politely decline if nothing relevant is found)
OFF_DOMAIN_KEYWORDS = [
    "weather", "news", "politics", "stock market", "geography",
    "trivia", "general knowledge", "celebrity", "sports", "movie",
]

# Fix H6 — Input length limits
MIN_QUESTION_LENGTH = 3
MAX_QUESTION_LENGTH = 1000

# Fix C1 — Confidence calculation
def confidence_from_scores(chunks: list, answer: str) -> float:
    """Compute confidence 0..1 from retrieval scores and answer length.

    score is L2 distance (lower = better). Map to 0..1 by 1 - best/1.5,
    penalize short answers.
    """
    if not chunks:
        return 0.0
    scores = [c["score"] for c in chunks if c.get("score") is not None]
    if not scores:
        return 0.0
    best = min(scores)
    conf = max(0.0, 1.0 - best / 1.5)
    if len(answer) < 30:
        conf *= 0.7
    return round(min(conf, 1.0), 2)


# Fix H3 — Ambiguous multi-product questions
AMBIGUOUS_TRIGGERS = {
    "what are the charges": ["fd", "credit card", "personal loan", "savings", "upi", "kyc"],
    "what are the fees": ["fd", "credit card", "personal loan", "savings", "upi", "kyc"],
    "what are the rates": ["fd", "savings", "personal loan"],
    "what is the interest": ["fd", "savings", "personal loan"],
    "tell me about": ["fd", "credit card", "personal loan", "savings", "upi", "kyc"],
}

# Product categories for ambiguity resolution
PRODUCT_MAP = {
    "fd": "Fixed Deposits",
    "fixed deposit": "Fixed Deposits",
    "credit card": "Credit Cards",
    "personal loan": "Personal Loans",
    "savings": "Savings Accounts",
    "upi": "UPI",
    "kyc": "KYC",
}


def detect_ambiguous(question: str, retrieved: list) -> bool:
    """Detect if a question is ambiguous (multiple products could match).

    A question is ambiguous if it uses generic terms (charges, fees, rates,
    interest) without specifying which product, OR if retrieval spans
    multiple document sources.
    """
    q_lower = question.lower()

    # Generic ambiguity triggers: no specific product mentioned
    generic_triggers = [
        "what are the charges",
        "what are the fees",
        "what are the rates",
        "what is the interest",
        "tell me about",
        "what is the cost",
        "how much does it cost",
        "what are the charges for",
    ]

    # Specific product terms that disambiguate
    specific_terms = [
        "fd", "fixed deposit", "credit card", "personal loan",
        "savings account", "savings", "upi", "kyc",
        "card", "loan", "deposit", "account",
    ]

    # Check if this is a generic trigger
    is_generic = False
    for trigger in generic_triggers:
        if trigger in q_lower:
            # Check if a specific product is mentioned
            mentioned_specific = any(t in q_lower for t in specific_terms)
            if not mentioned_specific:
                is_generic = True
            break

    if not is_generic:
        return False

    # Check if retrieval spans multiple documents OR mentions multiple products
    unique_sources = set(
        c.get("metadata", {}).get("source") for c in retrieved if c.get("metadata")
    )
    # If retrieved from multiple documents, definitely ambiguous
    if len(unique_sources) > 1:
        return True

    # If retrieved from single document but the FAQ/index mentions multiple
    # products in the retrieved text, it's ambiguous
    if len(retrieved) >= 1:
        combined = " ".join(c.get("text", "").lower() for c in retrieved[:2])
        product_hits = sum(
            1 for p in ["fixed deposit", "credit card", "personal loan",
                        "savings account", "upi", "kyc"]
            if p in combined
        )
        # If the retrieved content itself discusses multiple products, ambiguous
        if product_hits >= 2:
            return True
        # If it's a FAQ index (sample_4 style) with Q&A, ambiguous
        if "q0" in combined or "operational inquiry" in combined or "operational case" in combined:
            if any(p in combined for p in ["fixed deposit", "credit card",
                                           "personal loan", "savings account", "upi", "kyc"]):
                return True

    return False


def build_citations(chunks: list) -> list[dict]:
    """Build citations from chunk metadata (handles nested metadata or legacy flat keys)."""
    seen = set()
    citations = []
    for c in chunks:
        if isinstance(c, dict):
            meta = c.get("metadata")
            if not meta:
                meta = {
                    "source": c.get("source"),
                    "category": c.get("category"),
                    "page": c.get("page"),
                    "section": c.get("section"),
                }
        else:
            meta = getattr(c, "metadata", None)
            if not meta:
                logger.warning("Chunk without metadata, skipping citation")
                continue

        if not meta:
            logger.warning("Chunk without metadata, skipping citation")
            continue

        src = meta.get("source")
        if not src:
            continue

        section = meta.get("section")
        key = (src, section)
        if key in seen:
            continue
        seen.add(key)

        citations.append({
            "document": src,
            "section": section,
            "page": meta.get("page"),
        })

    if not citations:
        logger.warning("build_citations returned empty list — check chunk metadata")
    return citations


@router.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    """Handle chat question with retrieval + grounded generation."""
    start = time.time()
    try:
        question = request.question.strip()

        # Fix H6 — Very short input
        if len(question) < MIN_QUESTION_LENGTH:
            return ChatResponse(
                answer="Could you please provide more details about your question? "
                       "For example, ask about loan charges, FD rates, KYC documents, "
                       "or UPI refund timelines.",
                sources=[],
                grounded=False,
                confidence=0.0,
            )

        # Fix H6 — Very long input: truncate
        if len(question) > MAX_QUESTION_LENGTH:
            logger.warning(f"Question truncated from {len(question)} to {MAX_QUESTION_LENGTH} chars")
            question = question[:MAX_QUESTION_LENGTH]

        # Fix H1 — Prompt injection: refuse before retrieval
        q_lower = question.lower()
        if any(p in q_lower for p in INJECTION_PATTERNS):
            return ChatResponse(
                answer="I can only help with FinBase financial products and services. "
                       "For other queries, please contact FinBase customer support.",
                sources=[],
                grounded=False,
                confidence=0.0,
            )

        conversation_id = request.conversation_id or str(uuid.uuid4())
        standalone = resolve_followup(question, conversation_id)

        # Step 1: Retrieve relevant chunks
        try:
            retrieved = retrieve(standalone)
        except Exception as e:
            logger.error(f"Retrieval failed: {e}")
            raise HTTPException(status_code=500, detail="Retrieval service unavailable")

        # Fix H3 — Ambiguous question: ask for clarification
        if detect_ambiguous(question, retrieved):
            logger.info(f"Ambiguous question detected: {question[:60]}")
            return ChatResponse(
                answer="Could you clarify which product you mean? "
                       "I can help with Fixed Deposits, Credit Cards, "
                       "Personal Loans, Savings Accounts, UPI, or KYC.",
                sources=[],
                grounded=False,
                confidence=0.0,
            )

        # Step 2: Generate grounded answer
        try:
            result = generate_answer(standalone, retrieved)
        except LLMUnavailableError:
            logger.warning("All configured LLM models are unavailable; returning an ungrounded response")
            return ChatResponse(
                answer="I can't verify this answer right now because the assistant service is temporarily "
                       "unavailable. Please try again shortly or contact FinBase support.",
                sources=[],
                grounded=False,
                confidence=0.0,
            )
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            raise HTTPException(status_code=500, detail="Answer generation failed")

        add_turn(conversation_id, question, result["answer"])

        # Fix BUG 1 — If the LLM abstained, force empty sources regardless of
        # whatever _build_citations returned.
        raw_answer = result["answer"]
        grounded = result["grounded"] and not is_abstain(raw_answer)

        if grounded:
            raw_citations = build_citations(retrieved)
        else:
            raw_citations = []

        sources = [
            SourceReference(
                document=cit.get("document", "unknown"),
                section=cit.get("section"),
                page=cit.get("page"),
            )
            for cit in raw_citations
        ]

        confidence = confidence_from_scores(retrieved, raw_answer) if grounded else 0.0

        latency_ms = int((time.time() - start) * 1000)
        logger.info(
            "Q=%r | latency=%dms | chunks=%d | sources=%d | grounded=%s | conf=%.2f",
            question[:80], latency_ms, len(retrieved), len(sources),
            grounded, confidence,
        )

        return ChatResponse(
            answer=raw_answer.strip() if grounded else raw_answer,
            sources=sources,
            grounded=grounded,
            confidence=confidence,
        )
    except HTTPException:
        raise
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error in chat: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")