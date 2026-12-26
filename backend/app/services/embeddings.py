"""Embedding service using Google Gemini Embedding API (google-genai SDK).

Public API:
- embed_texts(list[str]) -> list[list[float]]
- embed_query(str) -> list[float]

Model: gemini-embedding-001, 768-dim.
Free-tier quota: ~100 RPM / 30,000 TPM / 1,000 RPD per project.

Multi-key rotation:
- Cycles through settings.api_keys (LLM_API_KEY, LLM_API_KEY_2, LLM_API_KEY_3)
- On 429 from one key, marks it in cooldown and tries the next key
- Small batches + sleep keep TPM under limit
"""

import logging
import time
from typing import List

from google import genai
from google.genai import types

from app.config import settings

logger = logging.getLogger(__name__)

# Module-level singletons
_client = None
_client_idx = 0
_key_cooldown: dict[int, float] = {}     # key index -> timestamp until cooled down

# --- Safe free-tier config ---
EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIM = 768
BATCH_SIZE = 5
INTER_BATCH_SLEEP = 3.0
MAX_RETRIES = 6              # more retries because we cycle keys
MAX_RETRY_WAIT = 60.0        # per key retry cap (not daily reset wait)
DEFAULT_RETRY_AFTER = 5.0


def _get_api_keys() -> List[str]:
    """Return list of configured API keys (LLM_API_KEY + _2 + _3)."""
    keys = [settings.LLM_API_KEY]
    if getattr(settings, "LLM_API_KEY_2", ""):
        keys.append(settings.LLM_API_KEY_2)
    if getattr(settings, "LLM_API_KEY_3", ""):
        keys.append(settings.LLM_API_KEY_3)
    return keys


def _get_client_for_index(idx: int) -> genai.Client:
    """Create/cache a genai.Client for the given key index."""
    global _client
    # simple approach: fresh client per call is fine (cheap, once per batch)
    key = _get_api_keys()[idx]
    return genai.Client(
        api_key=key,
        http_options=types.HttpOptions(
            api_version="v1beta",
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )


def _pick_available_key_index() -> int | None:
    """Pick the next key that isn't in cooldown. Returns None if all cooled."""
    global _client_idx
    keys = _get_api_keys()
    n = len(keys)
    now = time.time()
    for _ in range(n):
        idx = _client_idx % n
        _client_idx += 1
        if _key_cooldown.get(idx, 0) < now:
            return idx
    return None


def _extract_retry_delay(error: Exception) -> float:
    """Extract retryDelay (seconds) from a 429 error."""
    try:
        msg = str(error)
        if "retryDelay" in msg:
            start = msg.find("retryDelay")
            snippet = msg[start:start + 40]
            digits = "".join(c for c in snippet if c.isdigit() or c == ".")
            if digits:
                return float(digits)
        if "retry in " in msg:
            start = msg.find("retry in ") + len("retry in ")
            snippet = msg[start:start + 15]
            digits = "".join(c for c in snippet if c.isdigit() or c == ".")
            if digits:
                return float(digits)
    except Exception:
        pass
    return DEFAULT_RETRY_AFTER


def _embed_batch(texts: List[str], task_type: str, key_idx: int) -> List[List[float]]:
    """Call Gemini embedding API once for one batch with a specific key."""
    client = _get_client_for_index(key_idx)
    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=texts,
        config=types.EmbedContentConfig(
            task_type=task_type,
            output_dimensionality=EMBEDDING_DIM,
        ),
    )
    return [list(emb.values) for emb in response.embeddings]


def _embed_batch_retry(texts: List[str], task_type: str) -> List[List[float]]:
    """Retry + rotate through keys on 429, capping waits."""
    last_error = None
    for attempt in range(MAX_RETRIES):
        idx = _pick_available_key_index()
        if idx is None:
            raise RuntimeError(
                "All API keys are in cooldown — daily quota exhausted. "
                "Wait for quota reset (midnight Pacific) or add a fresh project key."
            )

        try:
            return _embed_batch(texts, task_type, idx)
        except Exception as e:
            last_error = e
            msg = str(e)
            if "429" in msg:
                wait = _extract_retry_delay(e)
                if wait > MAX_RETRY_WAIT:
                    # This key hit daily quota; cool it long, try another key
                    logger.warning(
                        "Key #%d daily-quota (wait=%.0fs). Marking cooldown.",
                        idx, wait,
                    )
                    _key_cooldown[idx] = time.time() + wait
                    continue    # try next key immediately
                logger.warning(
                    "Key #%d 429 (attempt %d/%d, wait=%.1fs)",
                    idx, attempt + 1, MAX_RETRIES, wait,
                )
                _key_cooldown[idx] = time.time() + wait + 2.0
                time.sleep(min(wait, 5.0))   # short sleep, then try next key
                continue
            # Non-429 error — treat like retryable in case of transient network
            logger.warning("Embedding key #%d error: %s", idx, msg[:200])
            time.sleep(2.0)

    raise RuntimeError(
        f"Embedding API failed after {MAX_RETRIES} key attempts: {last_error}"
    )


def embed_texts(texts: List[str]) -> List[List[float]]:
    """Embed document chunks in small batches with pacing + key rotation."""
    if not texts:
        return []

    total_batches = (len(texts) + BATCH_SIZE - 1) // BATCH_SIZE
    results: List[List[float]] = []

    for batch_idx, i in enumerate(range(0, len(texts), BATCH_SIZE), start=1):
        batch = texts[i:i + BATCH_SIZE]
        logger.info(
            "Embedding batch %d/%d (%d texts)",
            batch_idx, total_batches, len(batch),
        )
        embeddings = _embed_batch_retry(batch, task_type="RETRIEVAL_DOCUMENT")
        results.extend(embeddings)
        if i + BATCH_SIZE < len(texts):
            time.sleep(INTER_BATCH_SLEEP)

    return results


def embed_query(query: str) -> List[float]:
    """Embed a single user query."""
    result = _embed_batch_retry([query], task_type="RETRIEVAL_QUERY")
    return result[0]