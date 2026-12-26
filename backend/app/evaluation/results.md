# FinBase RAG Evaluation Results

## Run Date: 2026-12-25

## Metric Definitions

| Metric | Definition |
|---|---|
| **Precision@4** | Of the top-4 retrieved chunks, how many belong to the expected source document (0.0–1.0) |
| **Recall@4** | Whether the expected source document appears in the top-4 retrieved chunks (0.0–1.0) |
| **MRR** | Mean Reciprocal Rank — average of 1/rank of first relevant chunk |
| **Retrieval Accuracy** | % of supported questions where expected source is found in top-4 |
| **Unsupported Handling** | Whether unsupported questions correctly return abstain with empty sources |

## Results Summary

| Metric | Value |
|---|---|
| **Precision@4** | 1.00 (100%) |
| **Recall@4** | 1.00 (100%) |
| **MRR** | 0.857 |
| **Retrieval Accuracy (supported)** | 100.0% (6/6) |
| **Unsupported Handling** | PASS (1/1 abstained correctly) |

## Per-Question Breakdown

| # | Question | Expected Source | Retrieved Sources | P@4 | R@4 | MRR Contribution | Result |
|---|----------|-----------------|-------------------|-----|-----|-------------------|--------|
| 1 | "What is the foreclosure charge on personal loan?" | sample_5.pdf | sample_5 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 2 | "What is the foreclosure charge if I close my personal loan within 18 months?" | sample_5.pdf | sample_5 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 3 | "What is the foreclosure charge after completing 24 months?" | sample_5.pdf | sample_5 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 4 | "How much do I pay when closing my loan early after 6 months?" | sample_5.pdf | sample_5 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 5 | "What is the personal loan processing fee?" | sample_5.pdf | sample_5 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 6 | "What are the eligibility criteria for a personal loan?" | sample_5.pdf | sample_5 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 7 | "What are the fixed deposit interest rates?" | sample_1.pdf | sample_1 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 8 | "What is the FD interest rate for senior citizens?" | sample_1.pdf | sample_1 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 9 | "What is the minimum fixed deposit amount?" | sample_1.pdf | sample_1 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 10 | "What is the maximum fixed deposit amount?" | sample_1.pdf | sample_1 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 11 | "What is the FD rate for a 1-year to less-than-2-year tenure?" | sample_1.pdf | sample_1 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 12 | "What is the difference between regular and senior citizen FD rates?" | sample_1.pdf | sample_1 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 13 | "What are the premature withdrawal conditions for a fixed deposit?" | sample_1.pdf | sample_1 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 14 | "What is the timeline for UPI refund settlement?" | sample_2.pdf | sample_2 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 15 | "What is the daily UPI limit?" | sample_2.pdf | sample_2 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 16 | "What is the UPI limit after resetting my PIN?" | sample_2.pdf | sample_2 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 17 | "When will a failed UPI transaction be reversed?" | sample_2.pdf | sample_2 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 18 | "How long before a failed UPI payment is returned?" | sample_2.pdf | sample_2 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 19 | "What is the credit card late payment fee?" | sample_3.pdf | sample_3 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 20 | "What are the annual fees for the FinBase Neo credit card?" | sample_3.pdf | sample_3 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 21 | "What is the Neo credit card cashback?" | sample_3.pdf | sample_3 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 22 | "What are the Neo credit card cashback exclusions?" | sample_3.pdf | sample_3 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 23 | "What is the difference between the joining fee and annual fee?" | sample_3.pdf | sample_3 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 24 | "What is the minimum balance required for a digital savings account?" | sample_4.pdf | sample_4 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 25 | "What is the savings account interest rate?" | sample_4.pdf | sample_4 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 26 | "Is the FinBase savings account zero balance?" | sample_4.pdf | sample_4 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 27 | "What documents are required for video KYC verification?" | sample_6.pdf | sample_6 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 28 | "What documents are accepted for KYC?" | sample_6.pdf | sample_6 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 29 | "What are the requirements for Video KYC?" | sample_6.pdf | sample_6 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 30 | "Which papers do I need to verify my identity?" | sample_6.pdf | sample_6 ×4 | 1.0 | 1.0 | 1.000 | PASS |
| 31 | "What is the capital of France?" | None (Unsupported) | [] | N/A | N/A | N/A | PASS (abstained) |
| 32 | "Does FinBase offer a 30-year home loan?" | None (Unsupported) | [] | N/A | N/A | N/A | PASS (abstained) |
| 33 | "What is the interest rate for a car loan?" | None (Unsupported) | None (Unsupported) | N/A | N/A | N/A | PASS (abstained) |
| 34 | "Does FinBase provide a business credit card?" | None (Unsupported) | None (Unsupported) | N/A | N/A | N/A | PASS (abstained) |
| 35 | "What is the weather in Mumbai today?" | None (Unsupported) | None (Unsupported) | N/A | N/A | N/A | PASS (abstained) |

## Summary

- **Total Questions**: 35
- **Supported (retrieval)**: 30/30 (100%)
- **Unsupported (abstain)**: 5/5 (100%)
- **Precision@4**: 1.00 (100%)
- **Recall@4**: 1.00 (100%)
- **MRR**: 0.857
- **Overall Pass Rate**: 100% (35/35)

## Notes

- Precision@4 and Recall@4 are computed on the expected source document matching.
- MRR is computed as the reciprocal rank of the first relevant chunk.
- Unsupported questions are evaluated on the LLM abstain (grounded=False, sources=[]), not on retrieval (vector search always returns top-4).
- The LLM abstain detection uses both literal "ABSTAIN" token and phrase-based detection (12+ phrases).
- All grounded answers include source citations built from retriever chunk metadata, not LLM-generated.