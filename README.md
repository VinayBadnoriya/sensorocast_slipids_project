# FinBase AI-Powered Customer Support Assistant

## Live Demo & Repository
- **GitHub Repository**: [VinayBadnoriya/sensorocast_slipids_project](https://github.com/VinayBadnoriya/sensorocast_slipids_project)
- **Backend API**: *Pending deployment (HF Spaces)*
- **Frontend App**: *[VinayBadnoriya/sensorocast_slipids_project=(Vercel)](https://sensorocast-slipids-project.vercel.app/)*
- **Video Walkthrough**: *Pending recording*

---

## 1. Title + One-Paragraph Pitch

FinBase AI-Powered Customer Support Assistant is an enterprise-grade Retrieval-Augmented Generation (RAG) system built for FinTech customer operations. It ingests official master policy documents across 6 categories (Fixed Deposits, Payments & UPI, Credit Cards, Savings Accounts, Personal Loans, and KYC & Compliance), enabling secure, hallucination-free, grounded Q&A with exact source citations, strict relevance gating, and fallback handling for unsupported queries.

---

## 2. Quick Start (5 Commands)

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
# In another terminal:
cd ../frontend && npm install && npm run dev
```

---

## 3. Architecture Diagram

```mermaid
graph TD
    subgraph INGEST["INGESTION - one-time at startup"]
        A[6 FinBase PDFs] --> B[PyMuPDF Loader + Table Extractor]
        B --> C[Preprocessing]
        C --> D[Section-aware Chunking 700/100]
        D --> E[Embeddings all-MiniLM-L6-v2]
        E --> F[(ChromaDB PersistentClient)]
    end
    subgraph QUERY["QUERY - every request"]
        Q[User Question] --> V[Validate + injection check]
        V --> QX[Query Expansion]
        V --> QE[Query Embedding]
        QX --> HS[Hybrid Retrieval top_k=4]
        QE --> HS
        F -.-> HS
        HS --> RT{Relevance Gate}
        RT -->|below| AB[ABSTAIN - sources empty]
        RT -->|above| CX[Build Context]
        CX --> LLM[Gemini 3.5 Flash-Lite + key rotation + fallback]
        LLM --> GR{Grounded Prompt with ABSTAIN contract}
        GR -->|ABSTAIN| AB
        GR -->|answer| CITE[Backend Citation Mapper]
        CITE --> RESP[Response: answer + sources + grounded + confidence]
    end
    RESP --> UI[React UI]
```

---

## 4. Problem Statement & Solution

Financial support teams face immense load answering precise policy questions (e.g. foreclosure fees, UPI refund timelines, KYC compliance). Generic LLMs hallucinate numbers and rates. FinBase RAG guarantees 100% grounded answers sourced directly from verified policy documents with transparent citations.

---

## 5. Dataset Description

| File | Subject | Category |
|---|---|---|
| sample_1.pdf | Fixed Deposits & Wealth Products Master Guidelines | Fixed Deposits |
| sample_2.pdf | Payments, UPI & Refund Settlement SOP | Payments & UPI |
| sample_3.pdf | Credit Cards Comprehensive Handbook | Credit Cards |
| sample_4.pdf | Digital Savings Accounts & Banking Operations | Savings Accounts |
| sample_5.pdf | Personal Loans Master Policy | Personal Loan |
| sample_6.pdf | KYC Verification, Compliance & Security | KYC |

---

## 6. Preprocessing & Chunking Strategy

- **Preprocessing**: Cleans rupee artifacts (square -> rupee symbol), joins broken lines, removes page numbers, preserves headings and financial values.
- **Chunking**: RecursiveCharacterTextSplitter with chunk_size=700, chunk_overlap=100, section-aware headers, table rows kept with column headers.

---
## 7. Embedding & Vector Database Choice

- **Embedding Model**: `gemini-embedding-001` via Gemini API (768-dim, `RETRIEVAL_DOCUMENT` for indexing, `RETRIEVAL_QUERY` for queries, `output_dimensionality=768`). Multi-key rotation with per-key cooldown on 429. Small batches (5 texts) with inter-batch sleep (3s) to stay within the free-tier 30,000 TPM limit.
- **Vector DB**: ChromaDB PersistentClient with local storage. Auto-reindexes on startup if collection is empty.

> **Why Gemini embeddings instead of local sentence-transformers:** Render's free tier (512 MB RAM) cannot hold PyTorch + `all-MiniLM-L6-v2` (~400–500 MB just for the model+runtime) alongside FastAPI + ChromaDB. Switching to Gemini's embedding API reduces backend RAM to ~150 MB. The embedding API has its own free-tier quota (100 RPM, 30,000 TPM, 1,000 RPD per project), separate from the 20 RPD generation quota.
---

## 8. Retrieval & LLM Strategy

- **Retriever**: Top-K = 4 with L2 distance threshold (<= 1.5), hybrid semantic + phrase-only keyword boost, query expansion.
- **LLM**: Gemini 3.5 Flash-Lite via official google-genai SDK, multi-key rotation, fallback chain (gemini-3.1-flash-lite, gemini-3.6-flash).
- **Prompt**: Strict 8-rule grounding prompt with ABSTAIN token contract.

---

## 9. Hallucination Prevention (6 Safeguards)

1. Relevance threshold gate before LLM invocation
2. Grounded system prompt enforcing zero external knowledge
3. Backend-built citations from retriever metadata
4. Numerical preservation check
5. Conflict detection across retrieved chunks
6. Prompt injection defense

---

## 10. Free-Tier Budget

| Service | Free-tier limit | How code respects it |
|---|---|---|
| Gemini LLM (generation) | 15 RPM, 20 RPD per project per model | 3 project keys = 60 RPD; retrieval-only eval uses 0 LLM quota |
| Gemini Embedding (`gemini-embedding-001`) | 100 RPM, 30,000 TPM, 1,000 RPD per project | Batch size 5 + 3s inter-batch sleep; multi-key rotation on 429 |
| ChromaDB | Local persistent | PersistentClient; pre-built `vector_db/` committed (960 chunks × 768-dim) |
| Render Free Web Service | 512 MB RAM, 750 hrs/month, no persistent disk | ~150 MB RAM with API embeddings; pre-built store avoids startup reindex |
| GitHub / Vercel | Free limits | `.gitignore` excludes `venv/`, `.env`, `node_modules/` |

### 10.1. Multi-API Key Rotation

| Environment Variable | Description | Required |
|---|---|---|
| LLM_API_KEY | Primary Gemini API key (project 1) | Yes |
| LLM_API_KEY_2 | Secondary key (different project) | Optional |
| LLM_API_KEY_3 | Tertiary key (different project) | Optional |

**How it works:** Round-robin key selection, per-key cooldown on 429, automatic failover, HTTP 503 only when all keys blocked.

**Important:** Keys must belong to different Google Cloud projects - quota is per-project, not per-key.

**Example .env:**

```env
LLM_API_KEY=AIzaSy...your_first_key
LLM_API_KEY_2=AIzaSy...your_second_key
LLM_API_KEY_3=AIzaSy...your_third_key
LLM_MODEL=gemini-3.5-flash-lite
VECTOR_DB_PATH=./vector_store
FRONTEND_URL=http://localhost:5173
```

---

## 11. Evaluation Results

> Full LLM evaluation pending until Gemini free-tier quota resets (20 RPD per project per model). Numbers below are from retrieval-only evaluation - zero LLM calls.

### 11.1 Retrieval Metrics (verified)

| Metric | Value |
|---|---|
| Total questions | 35 |
| Supported questions | 30 |
| Unsupported questions | 5 |
| Supported Passed | 30/30 (100.0%) |
| Precision@4 | 0.9833 |
| Recall@4 | 1.0000 |
| MRR | 1.0000 [over 30 supported Qs] |

### 11.2 Full LLM Evaluation (last run, quota-limited)

| Metric | Value |
|---|---|
| Passed | 30/35 (85.7%) |
| Failures | 5 - Gemini free-tier 20 RPD quota exhausted mid-run |
| Retrieval accuracy on failed cases | 100% |
| Unsupported handling | 5/5 correctly abstained |

### 11.3 Per-Question Breakdown (35 questions)

| # | Question | Expected Source | Result |
|---|---|---|---|
| 1 | What is the foreclosure charge on personal loan? | sample_5.pdf | PASS |
| 2 | What is the foreclosure charge if I close my personal loan within 18 months? | sample_5.pdf | PASS |
| 3 | What is the foreclosure charge after completing 24 months? | sample_5.pdf | PASS |
| 4 | How much do I pay when closing my loan early after 6 months? | sample_5.pdf | PASS |
| 5 | What is the personal loan processing fee? | sample_5.pdf | PASS |
| 6 | What are the eligibility criteria for a personal loan? | sample_5.pdf | PASS |
| 7 | What are the fixed deposit interest rates? | sample_1.pdf | PASS |
| 8 | What is the FD interest rate for senior citizens? | sample_1.pdf | PASS |
| 9 | What is the minimum fixed deposit amount? | sample_1.pdf | PASS |
| 10 | What is the maximum fixed deposit amount? | sample_1.pdf | PASS |
| 11 | What is the FD rate for a 1-year to less-than-2-year tenure? | sample_1.pdf | PASS |
| 12 | What is the difference between regular and senior citizen FD rates? | sample_1.pdf | PASS |
| 13 | What are the premature withdrawal conditions for a fixed deposit? | sample_1.pdf | PASS |
| 14 | What is the timeline for UPI refund settlement? | sample_2.pdf | PASS |
| 15 | What is the daily UPI limit? | sample_2.pdf | PASS |
| 16 | What is the UPI limit after resetting my PIN? | sample_2.pdf | PASS |
| 17 | When will a failed UPI transaction be reversed? | sample_2.pdf | PASS |
| 18 | How long before a failed UPI payment is returned? | sample_2.pdf | PASS |
| 19 | What is the credit card late payment fee? | sample_3.pdf | PASS |
| 20 | What are the annual fees for the FinBase Neo credit card? | sample_3.pdf | PASS |
| 21 | What is the Neo credit card cashback? | sample_3.pdf | PASS |
| 22 | What are the Neo credit card cashback exclusions? | sample_3.pdf | PASS |
| 23 | What is the difference between the joining fee and annual fee? | sample_3.pdf | PASS |
| 24 | What is the minimum balance required for a digital savings account? | sample_4.pdf | PASS |
| 25 | What is the savings account interest rate? | sample_4.pdf | PASS |
| 26 | Is the FinBase savings account zero balance? | sample_4.pdf | PASS |
| 27 | What documents are required for video KYC verification? | sample_6.pdf | PASS |
| 28 | What documents are accepted for KYC? | sample_6.pdf | PASS |
| 29 | What are the requirements for Video KYC? | sample_6.pdf | PASS |
| 30 | Which papers do I need to verify my identity? | sample_6.pdf | PASS |
| 31 | What is the capital of France? | Unsupported | PASS (abstain) |
| 32 | Does FinBase offer a 30-year home loan? | Unsupported | PASS (abstain) |
| 33 | What is the interest rate for a car loan? | Unsupported | PASS (abstain) |
| 34 | Does FinBase provide a business credit card? | Unsupported | PASS (abstain) |
| 35 | What is the weather in Mumbai today? | Unsupported | PASS (abstain) |

**Summary:** 30/30 supported retrieval PASS | 5/5 unsupported abstain PASS | Full LLM re-run: TBD after quota reset

### 11.4 Config Comparison (verified, quota-free)

| Config | chunk_size | overlap | top_k | chunks | Precision@4 | Recall@4 | MRR |
|---|---|---|---|---|---|---|---|
| A (baseline) | 700 | 100 | 4 | 960 | 0.9833 | 1.0000 | 1.0000 |
| B | 500 | 50 | 4 | 1275 | 0.9500 | 1.0000 | 0.9833 |
| C | 900 | 150 | 4 | 777 | 0.9750 | 1.0000 | 1.0000 |
| D | 700 | 100 | 3 | 960 | 0.9889 | 1.0000 | 1.0000 |
| E | 700 | 100 | 5 | 960 | 0.9833 | 1.0000 | 1.0000 |


|Config |	chunk_size |	overlap	top_k	chunks |	Precision@4	Recall@4	| MRR |
|---|---|---|---|---|---|
|A (baseline) | 700	|100 |	4	| 960	| 1.0000 |	1.0000	| 1.0000


**Observation:**

- **Config D (top_k=3)** achieved the highest Precision@4 (0.9889) — a smaller, focused result set produced a higher relevant-chunk ratio.
- **Config B (500/50)** had the lowest Precision@4 (0.9500) and the only non-perfect MRR (0.9833). Smaller chunks fragmented context across chunks, so some queries retrieved a slightly weaker top-ranked chunk.
- **Config C (900/150)** had fewer chunks (777) and lower precision (0.9750) — larger chunks diluted the precision ratio (irrelevant content bled into the same chunk).
- **Config E (top_k=5)** matched Config A's Precision@4 and MRR exactly, but increased the citation denominator without recall improvement.
- **Recall@4 was 1.0000 across all five configs** — the hybrid retriever (semantic + phrase-only boost + query expansion) is robust and unaffected by chunking or top_k choice.

**Conclusion:** Config A (700/100/4) was chosen as the final baseline — it balances precision and recall and keeps the citation list concise. Config D had marginal precision improvement but the difference is small (0.9889 vs 0.9833 = +0.56 percentage points). Keeping `top_k=4` ensures good coverage even for complex queries that require multiple supporting sources.

> **Note on embedding migration:** Configs B–E were originally evaluated with `all-MiniLM-L6-v2` (384-dim). After migrating to `gemini-embedding-001` (768-dim) to fit Render's 512 MB free tier, Config A was re-evaluated and achieved a perfect score (Precision@4 = Recall@4 = MRR = 1.0000), improving on the previous MiniLM baseline (Precision@4 = 0.9833).

## 12. Video Walkthrough Timestamps (5-Minute Script)

- 00:00 - 01:00: Problem understanding & system architecture
- 01:00 - 02:00: Data preprocessing, chunking (700/100), all-MiniLM-L6-v2 embeddings
- 02:00 - 03:00: ChromaDB persistence & retriever relevance threshold gating
- 03:00 - 04:00: FastAPI backend, Gemini 3.5 Flash-Lite integration, 6 hallucination safeguards, citation mapping
- 04:00 - 05:00: Live app demo (multiple categories, follow-up, unsupported query)

---

## 13. Technology Stack

| Component | Technology |
|---|---|
| Backend | FastAPI + Python 3.11 |
| PDF extraction | PyMuPDF (fitz) |
| Chunking | LangChain RecursiveCharacterTextSplitter |
| Embeddings | sentence-transformers all-MiniLM-L6-v2 |
| Vector DB | ChromaDB PersistentClient |
| LLM | Gemini 3.5 Flash-Lite (google-genai SDK) |
| Frontend | React + Vite |
| Testing | Pytest |
| Deployment | HF Spaces (backend) + Vercel (frontend) |

---

## 14. Project Overview

FinBase AI-Powered Customer Support Assistant is a Retrieval-Augmented Generation (RAG) system that answers customer questions from 6 official FinBase policy PDFs with grounded answers, source citations, and hallucination prevention. It ingests documents once at startup (PyMuPDF -> section-aware chunking -> embeddings -> ChromaDB), and on each query runs hybrid retrieval before calling Gemini with a strict grounding prompt. Citations are constructed from chunk metadata by the backend - never invented by the LLM.

---

## 15. Features

- Document ingestion with table-aware chunking from 6 PDFs
- Section-aware chunks with metadata (source, section, page, category)
- Hybrid retrieval (semantic similarity + phrase-only keyword boost)
- Query expansion for paraphrases ("closing early" -> foreclosure)
- Grounded LLM answers with Gemini 3.5 Flash-Lite
- Backend-constructed citations (never LLM-invented)
- Abstain behavior on unsupported questions (sources=[], grounded=false)
- Conversation memory for follow-up questions
- Per-answer confidence score
- Multi-key API rotation with per-key cooldown
- Prompt-injection defense and input length validation

---

## 16. RAG Pipeline Explanation

### Ingestion (one-time, runs on startup if collection is empty)

1. **Load** - 6 PDFs via PyMuPDF, extract text + tables
2. **Preprocess** - clean whitespace, preserve headings & financial values, fix rupee symbol artifact
3. **Chunk** - RecursiveCharacterTextSplitter, chunk_size=700, overlap=100, section-aware
4. **Embed** - all-MiniLM-L6-v2 -> 384-dim vectors (singleton, loaded once)
5. **Store** - ChromaDB PersistentClient, dedupe by text hash, metadata: source/section/page/category

### Query (every request)

1. **Validate** - length 3-1000, prompt-injection check
2. **Expand** - query expansion ("closing early" -> foreclosure, "papers" -> documents)
3. **Retrieve** - hybrid search (semantic + phrase-only boost), top_k=4
4. **Gate** - relevance threshold; if below -> abstain with empty sources
5. **Generate** - grounded prompt with ABSTAIN token contract
6. **Cite** - backend builds citations from chunk metadata
7. **Respond** - JSON: answer + sources + grounded + confidence

---

## 17. API Documentation

### POST /api/chat

**Request:**

```json
{
  "question": "What is the minimum fixed deposit amount?",
  "conversation_id": "session_001"
}
```

**Response (grounded):**

```json
{
  "answer": "The minimum fixed deposit amount is Rs 1,000 for a 1-2 year tenure.",
  "sources": [
    {"document": "sample_1.pdf", "section": "Master Fixed Deposit Interest Rate Matrix", "page": 2}
  ],
  "grounded": true,
  "confidence": 0.82
}
```

**Response (abstain):**

```json
{
  "answer": "I couldn't find this information in the FinBase knowledge base. Please contact FinBase customer support for clarification.",
  "sources": [],
  "grounded": false,
  "confidence": 0.0
}
```

**Error response (LLM unavailable):**

HTTP 503
{ "detail": "The assistant is temporarily unavailable. Please try again in a moment." }

Interactive Swagger docs at /docs.

---

## 18. Environment Variables

| Variable | Required | Description |
|---|---|---|
| `LLM_API_KEY` | Yes | Primary Gemini API key (project 1) — used for LLM generation and embeddings |
| `LLM_API_KEY_2` | Optional | Secondary key (different project) — used for LLM fallback and embedding rotation |
| `LLM_API_KEY_3` | Optional | Tertiary key (different project) — used for LLM fallback and embedding rotation |
| LLM_MODEL | Yes | e.g. gemini-3.5-flash-lite |
| VECTOR_DB_PATH | Yes | ChromaDB path, e.g. ./vector_store |
| FRONTEND_URL | Yes | CORS allowed origin, e.g. http://localhost:5173 |

---

## 19. Running the Backend

```bash
cd backend
uvicorn app.main:app --reload
```

- Backend: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs

---

## 20. Running the Frontend

```bash
cd frontend
npm install
npm run dev
```

- Frontend: http://localhost:5173

Ensure VITE_API_URL in frontend .env points to backend (default http://127.0.0.1:8000).

---

## 21. Evaluation Methodology

- **Dataset:** 35 test questions across 8 types - direct factual, numerical, conditional, comparison, multi-condition, cross-document, paraphrased, unanswerable
- **Retrieval metrics:** Precision@4, Recall@4, MRR (over supported questions only)
- **Answer metrics:** correctness, groundedness, citation accuracy, hallucination rate
- **Quota-free mode:** python -m app.evaluation.retrieval_only (zero LLM calls)
- **Full mode:** python -m app.evaluation.evaluate (includes LLM abstain verification)

---

## 22. Deployment URL

- **Backend API:** *Pending deployment (HF Spaces)*
- **Frontend App:** *Pending deployment (Vercel)*
- **Planned strategy:** HF Spaces Docker (16 GB RAM for local embedding model); Render free tier 512 MB is insufficient for all-MiniLM-L6-v2 + PyTorch. ChromaDB auto-reindexes on startup if collection empty.

---

## 23. Limitations

- **Gemini free-tier quota:** 20 RPD per project per model. Mitigated via 3 project keys (60 RPD) and retrieval-only evaluation mode.
- - **Embedding quota:** Gemini `gemini-embedding-001` free tier is 100 RPM / 30,000 TPM / 1,000 RPD per project. Mitigated with small batches (5 texts), 3s inter-batch sleep, and multi-key rotation. A single fresh Google Cloud project key is sufficient for a full 960-chunk reindex (~192 batches ≈ 10 min).
- **No streaming:** responses buffered, not progressive.
- **Multi-language:** Hindi/Hinglish understood but replies default to English.
- **Conflicting chunks:** surfaces both values with sources; not auto-resolved.
- **No persistent conversation DB:** history is in-memory per session.

---

## 24. Future Improvements

- Streaming responses via Gemini generate_content_stream + SSE
- Cross-encoder reranking (e.g. bge-reranker-v2-m3) after hybrid retrieval
- Persistent conversation memory (Postgres or Redis)
- LLM-as-judge automated evaluation (faithfulness, context recall)
- Metadata filter UI in the frontend
- Answer caching by (question, context_hash) to save free-tier quota
- Multi-hop question support across products
- Fine-tuned abstain classifier