"""Evaluation script for RAG pipeline."""

import json
from pathlib import Path
from app.services.retriever import retrieve

DATA_DIR = Path(__file__).resolve().parents[1] / "evaluation"

def precision_at_k(retrieved_sources, expected_source, k=4):
    top_k = retrieved_sources[:k]
    return sum(1 for s in top_k if s == expected_source) / k

def recall_at_k(retrieved_sources, expected_source, k=4):
    top_k = retrieved_sources[:k]
    return 1.0 if expected_source in top_k else 0.0

def mrr(retrieved_sources, expected_source):
    for i, s in enumerate(retrieved_sources, 1):
        if s == expected_source:
            return 1.0 / i
    return 0.0

def evaluate_retrieval():
    """Evaluate retrieval Precision@K, Recall@K, MRR."""
    test_file = DATA_DIR / "test_questions.json"
    if not test_file.exists():
        print("test_questions.json not found")
        return

    with open(test_file, "r", encoding="utf-8") as f:
        tests = json.load(f)

    hits = 0
    mrr_sum = 0.0
    total = len(tests)

    print(f"Running evaluation on {total} test questions...\n")
    for t in tests:
        q = t["question"]
        expected = t["expected_source"]
        retrieved = retrieve(q)

        sources = [(r.get("metadata") or {}).get("source") or r.get("source") for r in retrieved]
        print(f"Q: {q}")
        print(f"Expected: {expected} | Retrieved: {sources}")

        if expected is None:
            # Unsupported question
            if not retrieved or all(r.get("score", r.get("distance", 1.0)) > 1.5 for r in retrieved):
                print("Result: PASS (correctly rejected unsupported)")
                hits += 1
            else:
                print("Result: FAIL (retrieved chunks for unsupported)")
        else:
            found = False
            for rank, src in enumerate(sources, start=1):
                if src == expected:
                    found = True
                    mrr_sum += 1.0 / rank
                    break
            if found:
                print("Result: PASS")
                hits += 1
                hits_at_k = 1
            else:
                print("Result: FAIL")
        print("-" * 50)

    accuracy = hits / total
    mrr = mrr_sum / total if total > 0 else 0
    print(f"\nEvaluation Summary:")
    print(f"Total Questions: {total}")
    print(f"Retrieval Accuracy / Success Rate: {accuracy * 100:.1f}%")
    print(f"Mean Reciprocal Rank (MRR): {mrr:.3f}")


if __name__ == "__main__":
    evaluate_retrieval()