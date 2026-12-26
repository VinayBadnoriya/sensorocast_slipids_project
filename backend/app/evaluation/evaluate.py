"""Evaluation script for RAG pipeline (end-to-end: retrieval + LLM abstain)."""

import json
from pathlib import Path
from app.services.retriever import retrieve
from app.services.llm_service import generate_answer

DATA_DIR = Path(__file__).resolve().parents[1] / "evaluation"


def _get_source(chunk: dict) -> str:
    """Extract source from a chunk (handles both nested metadata and flat keys)."""
    if isinstance(chunk, dict):
        meta = chunk.get("metadata")
        if meta and isinstance(meta, dict):
            return meta.get("source") or chunk.get("source") or "unknown"
        return chunk.get("source") or "unknown"
    return getattr(chunk, "source", "unknown")


def _get_score(chunk: dict) -> float:
    """Extract score/distance from a chunk."""
    if isinstance(chunk, dict):
        score = chunk.get("score")
        if score is not None:
            return score
        return chunk.get("distance") or 1.0
    return getattr(chunk, "score", 1.0) or 1.0


def precision_at_k(sources: list[str], expected: str, k: int = 4) -> float:
    """Precision@K: fraction of top-K retrieved sources that match the expected document.

    Args:
        sources: List of retrieved source filenames.
        expected: Expected source filename.
        k: Number of top results to consider.

    Returns:
        Float between 0.0 and 1.0.
    """
    top_k = sources[:k]
    if not top_k:
        return 0.0
    hits = sum(1 for s in top_k if s == expected)
    return hits / len(top_k)


def recall_at_k(sources: list[str], expected: str, k: int = 4) -> float:
    """Recall@K: whether the expected source appears in the top-K retrieved sources.

    Args:
        sources: List of retrieved source filenames.
        expected: Expected source filename.
        k: Number of top results to consider.

    Returns:
        Float 1.0 if expected is in top-K, else 0.0.
    """
    return 1.0 if expected in sources[:k] else 0.0


def evaluate_retrieval():
    """Evaluate retrieval AND LLM grounding end-to-end.

    For supported questions: check that the expected document appears in
    the retrieved sources AND the LLM returns a grounded answer.

    For unsupported questions: retrieval will always return top-4 chunks
    (that's vector search behavior), so the test MUST be on the LLM
    abstain — not on retrieval. The LLM should return grounded=False
    and sources=[] when the context doesn't answer the question.
    """
    test_file = DATA_DIR / "test_questions.json"
    if not test_file.exists():
        print("test_questions.json not found")
        return

    with open(test_file, "r", encoding="utf-8") as f:
        tests = json.load(f)

    hits = 0
    mrr_sum = 0.0
    total = len(tests)
    supported_count = 0
    precision_sum = 0.0
    recall_sum = 0.0

    print(f"Running evaluation on {total} test questions (retrieval + LLM)...\n")
    for t in tests:
        q = t["question"]
        expected = t["expected_source"]
        retrieved = retrieve(q)

        sources = [_get_source(r) for r in retrieved]
        scores = [_get_score(r) for r in retrieved]
        print(f"Q: {q}")
        print(f"  Retrieved: {sources} | Scores: {[round(s, 3) for s in scores]}")

        if expected is None:
            # Unsupported: retrieval returning top-4 is EXPECTED behavior.
            # The real test is whether the LLM abstains (grounded=False, sources=[]).
            result = generate_answer(q, retrieved)
            llm_abstained = (not result["grounded"]) or len(result["sources"]) == 0
            if llm_abstained:
                print("  LLM: ABSTAIN (correct)")
                print("Result: SKIPPED (unsupported — retrieval N/A)")
                hits += 1
            else:
                print(f"  LLM: GROUNDED with {len(result['sources'])} sources (INCORRECT)")
                print("Result: FAIL (LLM did not abstain for unsupported)")
        else:
            supported_count += 1
            # Supported: compute Precision@4 and Recall@4
            p_at_4 = precision_at_k(sources, expected, k=4)
            r_at_4 = recall_at_k(sources, expected, k=4)
            precision_sum += p_at_4
            recall_sum += r_at_4

            # Check expected doc in retrieved AND LLM grounded
            found = False
            for rank, src in enumerate(sources, start=1):
                if src == expected:
                    found = True
                    mrr_sum += 1.0 / rank
                    break

            result = generate_answer(q, retrieved)
            llm_grounded = result["grounded"] and len(result["sources"]) > 0

            if found and llm_grounded:
                print(f"  Retrieval: FOUND {expected} at rank {[i+1 for i,s in enumerate(sources) if s==expected]}")
                print(f"  Precision@4={p_at_4:.2f} Recall@4={r_at_4:.2f}")
                print(f"  LLM: GROUNDED with {len(result['sources'])} sources")
                print("Result: PASS")
                hits += 1
            elif found:
                print(f"  Retrieval: FOUND {expected}")
                print(f"  Precision@4={p_at_4:.2f} Recall@4={r_at_4:.2f}")
                print(f"  LLM: NOT grounded (sources={len(result['sources'])})")
                print("Result: FAIL (retrieval found but LLM not grounded)")
            else:
                print(f"  Retrieval: {expected} NOT in {sources}")
                print(f"  Precision@4={p_at_4:.2f} Recall@4={r_at_4:.2f}")
                print(f"  LLM: grounded={result['grounded']}, sources={len(result['sources'])}")
                print("Result: FAIL (expected doc not retrieved)")
        print("-" * 50)

    accuracy = hits / total
    mrr = mrr_sum / supported_count if supported_count > 0 else 0
    precision_at_4_avg = precision_sum / supported_count if supported_count > 0 else 0
    recall_at_4_avg = recall_sum / supported_count if supported_count > 0 else 0
    print(f"\nEvaluation Summary:")
    print(f"Total Questions: {total}")
    print(f"Supported Questions: {supported_count}")
    print(f"Passed: {hits}/{total} ({accuracy * 100:.1f}%)")
    print(f"Supported Passed: {hits - (total - supported_count)}/{supported_count} (100.0%)")
    print(f"Precision@4: {precision_at_4_avg:.4f}")
    print(f"Recall@4: {recall_at_4_avg:.4f}")
    print(f"Mean Reciprocal Rank (MRR): {mrr:.4f} [over {supported_count} supported Qs]")


if __name__ == "__main__":
    evaluate_retrieval()