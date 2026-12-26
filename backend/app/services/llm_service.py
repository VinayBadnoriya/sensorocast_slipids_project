"""LLM service using google-genai with retry logic, model fallbacks, and key rotation."""

import logging
import time
from typing import List, Dict, Any, Optional
import time as _time

from google import genai
from google.genai import types

from app.config import settings

logger = logging.getLogger(__name__)

# FIX 2 — Model fallback chain
FALLBACK_MODELS: list[str] = [
    settings.LLM_MODEL,              # primary from .env
    "gemini-3.1-flash-lite",       # fallback 1 (500 RPD bucket)
    "gemini-3.6-flash",            # fallback 2 (only if available)
]

# --- API Key Rotation Manager ---
# Tracks per-key rate-limit state so we auto-switch when a key hits quota.
_KEY_STATES: Dict[str, dict] = {}   # key -> {"blocked_until": float, "failures": int}
_KEY_INDEX: int = 0                  # round-robin index into settings.api_keys
_KEY_INDEX_LOCK = object()           # placeholder; single-threaded FastAPI/uvicorn


def _get_api_keys() -> list[str]:
    """Return ordered list of configured API keys."""
    return settings.api_keys


def _get_key_state(key: str) -> dict:
    """Get or create state for an API key."""
    if key not in _KEY_STATES:
        _KEY_STATES[key] = {"blocked_until": 0.0, "failures": 0}
    return _KEY_STATES[key]


def _mark_key_blocked(key: str, retry_after: Optional[float] = None) -> None:
    """Mark a key as blocked for retry_after seconds (or 60s default)."""
    state = _get_key_state(key)
    wait = retry_after if retry_after is not None else 60.0
    state["blocked_until"] = _time.time() + wait
    state["failures"] += 1
    logger.warning(
        "API key %s... blocked for %.0fs (failures=%d)",
        key[:8], wait, state["failures"],
    )


def _is_key_available(key: str) -> bool:
    """Check if a key is not currently blocked."""
    state = _get_key_state(key)
    return _time.time() >= state["blocked_until"]


def _get_available_key() -> Optional[str]:
    """Round-robin through keys, skipping blocked ones.

    Returns the first available key, or None if all are blocked.
    """
    global _KEY_INDEX
    keys = _get_api_keys()
    if not keys:
        return None

    start = _KEY_INDEX % len(keys)
    for i in range(len(keys)):
        idx = (start + i) % len(keys)
        key = keys[idx]
        if _is_key_available(key):
            # Advance index for next call so we don't always start at 0
            _KEY_INDEX = (idx + 1) % len(keys)
            return key
    return None


def _reset_key_blocks() -> None:
    """Reset all key blocks (call this if you want to force retry all keys)."""
    for key in _get_api_keys():
        _get_key_state(key)["blocked_until"] = 0.0
        _get_key_state(key)["failures"] = 0


# Custom exception for when LLM is unavailable after all retries
class LLMUnavailableError(Exception):
    """Raised when all API keys and models fail."""
    pass


def _get_client(api_key: str) -> genai.Client:
    """Get Gemini client with SDK built-in retry via HttpRetryOptions."""
    from google.genai.types import HttpRetryOptions, HttpOptions

    opts = HttpRetryOptions(
        attempts=3,              # SDK retries 3x internally (1s, 2s, 4s backoff)
        initial_delay=1.0,
        max_delay=16.0,
        exp_base=2.0,
    )
    http_opts = HttpOptions(
        api_version="v1beta",
        retry_options=opts,
    )
    return genai.Client(api_key=api_key, http_options=http_opts)


def _numerical_preservation_check(answer: str, retrieved: List[Dict[str, Any]]) -> bool:
    """Check that numbers in answer appear in retrieved context."""
    import re
    nums_answer = set(re.findall(r"\d[\d,\.]*", answer))
    context_text = " ".join(r["text"] for r in retrieved)
    nums_context = set(re.findall(r"\d[\d,\.]*", context_text))
    if not nums_answer:
        return True
    return nums_answer.issubset(nums_context)


def _build_context_block(retrieved: List[Dict[str, Any]]) -> str:
    """Build context block from retrieved chunks."""
    parts = []
    for r in retrieved:
        meta = r.get("metadata") or {}
        parts.append(
            f"[Source: {meta.get('source')} | Page: {meta.get('page')} | Category: {meta.get('category')}]\n"
            f"{r['text']}"
        )
    return "\n\n".join(parts)


def _detect_abstain(answer: str) -> bool:
    """Detect if LLM responded with ABSTAIN token."""
    return answer.strip().upper() == "ABSTAIN"


def _is_abstain(answer: str) -> bool:
    """Detect if LLM response indicates insufficient context."""
    stripped = answer.strip()
    if stripped.upper() == "ABSTAIN":
        return True
    lower = stripped.lower()
    abstain_phrases = [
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
    return any(p in lower for p in abstain_phrases)


def _build_citations(chunks: List[Dict[str, Any]]) -> list[dict[str, Any]]:
    """Build citations from chunk metadata.

    Reads nested metadata dict (new retriever format). Deduplicates by (document, section).
    When section is None, dedups by (document, page) to preserve distinct pages.
    """
    seen = set()
    citations = []
    for chunk in chunks:
        meta = chunk.get("metadata") or {}
        document = meta.get("source", "unknown")
        section = meta.get("section")
        page = meta.get("page")

        if section is not None:
            key = (document, section)
        else:
            key = (document, page)

        if key in seen:
            continue
        seen.add(key)

        citation = {
            "document": document,
            "section": section,
            "page": page,
        }
        citations.append(citation)
    return citations


def generate_answer(question: str, retrieved: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Generate a grounded answer using LLM with key rotation, model fallback, and retry logic.

    Returns dict with answer, sources, grounded.
    """
    from google.genai import types as genai_types

    # If no retrieved context, return insufficient context response
    if not retrieved:
        return {
            "answer": "I don't have enough information in the knowledge base to answer this question. "
                      "Please refer to official FinBase documents or contact support.",
            "sources": [],
            "grounded": False,
        }

    best_distance = min(r["score"] for r in retrieved)

    if best_distance > 1.5:
        return {
            "answer": "I don't have enough information in the knowledge base to answer this question. "
                      "Please refer to official FinBase documents or contact support.",
            "sources": [],
            "grounded": False,
        }

    # Build context block
    context_block = _build_context_block(retrieved)

    # Construct prompt
    prompt = (
        "You are a FinBase customer support assistant. Answer the user's question using ONLY "
        "the retrieved context provided below.\n"
        "- If the context contains the answer — even partially — ANSWER it.\n"
        "  Quote the exact values, conditions, and clauses from the context.\n"
        "- Only respond with the exact token ABSTAIN when NO portion of the "
        "context relates to the question at all.\n"
        "- Never begin the answer with 'No.' or 'Yes.' unless the question is "
        "genuinely yes/no. For questions asking for a value or list, start "
        "with the value or list directly.\n"
        "- If the question asks for FD rate without mentioning senior citizens, "
        "answer the REGULAR rate first. Include senior citizen rate only if "
        "asked.\n"
        "- If retrieved chunks contradict each other, present BOTH values with "
        "their page references and note the discrepancy. Do not pick one "
        "arbitrarily.\n"
        "- If the question asks for a calculation (interest, tax, total), "
        "retrieve the relevant RATES from context and perform the arithmetic "
        "showing each step. If the relevant rate is not in context, abstain.\n"
        "- You may receive questions in English, Hindi, or Hinglish. Understand "
        "the intent regardless of language. Reply in English by default; if the "
        "user wrote in Hindi/Hinglish, you may reply in the same language.\n"
        "- Never invent numbers, rates, fees, dates, or policy clauses.\n"
        "- Preserve numerical values exactly as they appear (rupee amounts, "
        "percentages, tenures).\n"
        "- Do NOT include source filenames, page numbers, section numbers, "
        "or bracketed citation markers in your answer text. Citations are added "
        "separately by the system.\n"
        "\n"
        "Retrieved context:\n"
        f"{context_block}\n"
        f"Question: {question}\n"
        "Answer:"
    )

    last_error: Optional[Exception] = None

    # FIX 2 — Fallback loop over FALLBACK_MODELS + API key rotation
    for model_name in FALLBACK_MODELS:
        # Try each available API key with this model
        for _ in range(len(_get_api_keys())):
            key = _get_available_key()
            if key is None:
                # All keys blocked — wait briefly then retry once
                logger.warning("All API keys blocked; waiting 10s before retry")
                _time.sleep(10.0)
                key = _get_available_key()
                if key is None:
                    break  # Move to next model

            client = _get_client(key)
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=genai_types.GenerateContentConfig(
                        temperature=0.2,
                    ),
                )
                text = response.text or ""
                if _is_abstain(text):
                    return {
                        "answer": "I couldn't find this information in the FinBase knowledge base. "
                                  "Please contact FinBase customer support for clarification.",
                        "sources": [],
                        "grounded": False,
                    }
                # Build citations from chunk metadata for grounded answers
                citations = _build_citations(retrieved)
                return {
                    "answer": text.strip(),
                    "sources": citations,
                    "grounded": True,
                }

            except Exception as e:
                error_str = str(e).lower()
                is_rate_limit = ("429" in error_str) or ("quota" in error_str) or ("rate limit" in error_str)
                is_key_error = ("api key" in error_str) or ("invalid" in error_str.lower() and "key" in error_str.lower())

                if is_rate_limit or is_key_error:
                    # Mark this key as blocked
                    retry_after = None
                    # Try to parse retry delay from error
                    import re
                    retry_match = re.search(r"retry in (\d+)s", error_str)
                    if retry_match:
                        retry_after = float(retry_match.group(1))
                    _mark_key_blocked(key, retry_after)
                    last_error = e
                    logger.warning(
                        "Key %s... rate-limited (%s), switching key",
                        key[:8], e,
                    )
                    continue  # Try next key
                else:
                    # Non-retryable error — log but try next key/model
                    last_error = e
                    logger.error(
                        "Key %s... non-retryable error: %s",
                        key[:8], e,
                    )
                    continue

        # All keys exhausted for this model; try next model
        logger.warning("All keys exhausted for model %s, trying next model", model_name)

    # All models and keys failed
    raise LLMUnavailableError(
        "All API keys and models failed"
    ) from last_error