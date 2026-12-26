"""Quota-free retrieval evaluation — zero LLM calls."""
import json
from pathlib import Path
from app.services.retriever import retrieve

DATA = Path(__file__).resolve().parents[1] / "evaluation" / "test_questions.json"

def _src(c):
    m = c.get("metadata") or {}
    return m.get("source")

def p_at_k(sources, expected, k=4):
    top = sources[:k]
    return sum(1 for s in top if s == expected) / len(top) if top else 0.0

def r_at_k(sources, expected, k=4):
    return 1.0 if expected in sources[:k] else 0.0

tests = json.loads(DATA.read_text(encoding="utf-8"))
p_sum = r_sum = m_sum = 0.0
sup = unsup = passed = 0

for t in tests:
    chunks = retrieve(t["question"])
    sources = [_src(c) for c in chunks]
    exp = t["expected_source"]

    if exp is None:
        unsup += 1
        continue

    sup += 1
    p = p_at_k(sources, exp)
    r = r_at_k(sources, exp)
    rank = next((i for i, s in enumerate(sources, 1) if s == exp), None)
    m = (1.0 / rank) if rank else 0.0
    p_sum += p; r_sum += r; m_sum += m
    if rank:
        passed += 1

print("\n===== RETRIEVAL-ONLY SUMMARY (0 LLM calls) =====")
print(f"Total Questions : {len(tests)}")
print(f"Supported       : {sup}")
print(f"Unsupported     : {unsup}")
print(f"Supported Passed: {passed}/{sup} ({100*passed/sup:.1f}%)")
print(f"Precision@4     : {p_sum/sup:.4f}")
print(f"Recall@4        : {r_sum/sup:.4f}")
print(f"MRR             : {m_sum/sup:.4f} [over {sup} supported Qs]")