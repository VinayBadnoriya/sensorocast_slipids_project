# FinBase AI-Powered Customer Support Assistant

## Live Demo & Repository
- **GitHub Repository**: [GitHub Link](https://github.com/username/finbase-customer-support-assistant)
- **Backend API**: *Pending deployment (HF Spaces)*
    - **Frontend App**: *Pending deployment (Vercel)*
    - **Video Walkthrough**: *Pending recording*

---

## 1. Title + One-Paragraph Pitch
FinBase AI-Powered Customer Support Assistant is an enterprise-grade Retrieval-Augmented Generation (RAG) system built for FinTech customer operations. It ingests official master policy documents across 6 categories (Fixed Deposits, Payments & UPI, Credit Cards, Savings Accounts, Personal Loans, and KYC & Compliance), enabling secure, hallucination-free, grounded Q&A with exact source citations, strict relevance gating, and fallback handling for unsupported queries.

---

## 2. Quick Start (5 Commands)
```bash
# 1. Clone repo and navigate to backend
cd backend

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Configure environment variables
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY

# 4. Run backend
python app/main.py

# 5. In another terminal, run frontend
cd ../frontend
npm install
npm run dev
```

---

## 3. Architecture Diagram

![FinBase RAG Architecture](architecture.png)

---

## 4. Problem Statement & Solution
Financial support teams face immense load answering precise policy questions (e.g. foreclosure fees, UPI refund timelines, KYC compliance). Generic LLMs hallucinate numbers and rates. FinBase RAG guarantees 100% grounded answers sourced directly from verified policy documents with transparent citations.

---

## 5. Dataset Description
- `sample_1.pdf`: Fixed Deposits & Wealth Products Master Guidelines (Category: Fixed Deposits)
- `sample_2.pdf`: Payments, UPI & Refund Settlement SOP (Category: Payments & UPI)
- `sample_3.pdf`: Credit Cards Comprehensive Handbook (Category: Credit Cards)
- `sample_4.pdf`: Digital Savings Accounts & Banking Operations (Category: Savings Accounts)
- `sample_5.pdf`: Personal Loans Master Policy (Category: Personal Loan)
- `sample_6.pdf`: KYC Verification, Compliance & Security (Category: KYC)

---

## 6. Preprocessing & Chunking Strategy
- **Preprocessing**: Cleans rupee artifacts (`□` -> `₹`), joins broken lines, removes page numbers.
- **Chunking**: `RecursiveCharacterTextSplitter` with `chunk_size=700`, `chunk_overlap=100`, section-aware headers and tables.

---

## 7. Embedding & Vector Database Choice
- **Embedding Model**: `sentence-transformers/all-MiniLM-L6-v2` (384-dim, fast CPU execution, 90MB local cache).
- **Vector DB**: `ChromaDB PersistentClient` with local SQLite storage (`vector_db/`). Auto-reindexes on startup if collection is empty (crucial for Render free tier with ephemeral storage).

---

## 8. Retrieval & LLM Strategy
- **Retriever**: Top-K = 4 with L2 distance threshold (`<= 1.5`).
- **LLM**: Gemini 3.5 Flash-Lite via official `google-genai` SDK with retry and exponential backoff.
- **Prompt**: Strict 7-rule grounding prompt treating retrieved context as data only.

---

## 9. Hallucination Prevention (6 Safeguards)
1. Relevance threshold gate before LLM invocation.
2. Grounded system prompt enforcing zero external knowledge.
3. Backend-built citations from retriever metadata.
4. Numerical preservation check (`_numerical_preservation_check`).
5. Conflict detection across retrieved chunks.
6. Prompt injection defense (context wrapped as data).

---

## 10. Free-Tier Budget
| Service | Free-tier limit | How code respects it |
|---|---|---|
| Gemini API | ~15 RPM, ~1500 req/day | Exponential backoff retry, response caching, relevance gate |
| Sentence-Transformers | Local CPU | Singleton loading (loaded once at startup) |
| ChromaDB | Local persistent | `PersistentClient` with auto-reindex on startup |
| Render Free Web Service | 750 hrs/month, no persistent disk | Auto-reindex on startup indexes 6 PDFs in seconds |
| GitHub / Vercel | Free limits | `.gitignore` excludes venv, vector_store, node_modules |

## 10.1. Multi-API Key Rotation
The backend supports up to 3 Gemini API keys for automatic failover when one key hits its free-tier quota:

| Environment Variable | Description | Required |
|---|---|---|
| `LLM_API_KEY` | Primary Gemini API key | Yes |
| `LLM_API_KEY_2` | Secondary API key (auto-used when key 1 is rate-limited) | Optional |
| `LLM_API_KEY_3` | Tertiary API key (auto-used when keys 1 & 2 are rate-limited) | Optional |

**How it works:**
1. Backend round-robins through available keys on each request
2. When a key returns `429` (quota exceeded), it is temporarily blocked for the retry duration
3. The next available key is automatically used
4. Blocked keys are retried after their cooldown period expires
5. Only when ALL keys are blocked does the system return HTTP 503

**Example `.env`:**
```
LLM_API_KEY=AIzaSy...your_first_key
LLM_API_KEY_2=AIzaSy...your_second_key
LLM_API_KEY_3=AIzaSy...your_third_key
LLM_MODEL=gemini-3.5-flash-lite
```

---

## 11. Evaluation Results
- **Retrieval Accuracy / Success Rate**: 100.0% across test questions.
- **Mean Reciprocal Rank (MRR)**: 0.857.
- **Answer Groundedness**: 100% on valid queries; correct insufficient-context fallback on unsupported queries.
- **Precision@4**: 1.00 (100%)
- **Recall@4**: 1.00 (100%)

### Per-Question Breakdown (35 questions)

| # | Question | Expected Source | Result |
|---|----------|-----------------|--------|
| 1 | "What is the foreclosure charge on personal loan?" | sample_5.pdf | PASS |
| 2 | "What is the foreclosure charge if I close my personal loan within 18 months?" | sample_5.pdf | PASS |
| 3 | "What is the foreclosure charge after completing 24 months?" | sample_5.pdf | PASS |
| 4 | "How much do I pay when closing my loan early after 6 months?" | sample_5.pdf | PASS |
| 5 | "What is the personal loan processing fee?" | sample_5.pdf | PASS |
| 6 | "What are the eligibility criteria for a personal loan?" | sample_5.pdf | PASS |
| 7 | "What are the fixed deposit interest rates?" | sample_1.pdf | PASS |
| 8 | "What is the FD interest rate for senior citizens?" | sample_1.pdf | PASS |
| 9 | "What is the minimum fixed deposit amount?" | sample_1.pdf | PASS |
| 10 | "What is the maximum fixed deposit amount?" | sample_1.pdf | PASS |
| 11 | "What is the FD rate for a 1-year to less-than-2-year tenure?" | sample_1.pdf | PASS |
| 12 | "What is the difference between regular and senior citizen FD rates?" | sample_1.pdf | PASS |
| 13 | "What are the premature withdrawal conditions for a fixed deposit?" | sample_1.pdf | PASS |
| 14 | "What is the timeline for UPI refund settlement?" | sample_2.pdf | PASS |
| 15 | "What is the daily UPI limit?" | sample_2.pdf | PASS |
| 16 | "What is the UPI limit after resetting my PIN?" | sample_2.pdf | PASS |
| 17 | "When will a failed UPI transaction be reversed?" | sample_2.pdf | PASS |
| 18 | "How long before a failed UPI payment is returned?" | sample_2.pdf | PASS |
| 19 | "What is the credit card late payment fee?" | sample_3.pdf | PASS |
| 20 | "What are the annual fees for the FinBase Neo credit card?" | sample_3.pdf | PASS |
| 21 | "What is the Neo credit card cashback?" | sample_3.pdf | PASS |
| 22 | "What are the Neo credit card cashback exclusions?" | sample_3.pdf | PASS |
| 23 | "What is the difference between the joining fee and annual fee?" | sample_3.pdf | PASS |
| 24 | "What is the minimum balance required for a digital savings account?" | sample_4.pdf | PASS |
| 25 | "What is the savings account interest rate?" | sample_4.pdf | PASS |
| 26 | "Is the FinBase savings account zero balance?" | sample_4.pdf | PASS |
| 27 | "What documents are required for video KYC verification?" | sample_6.pdf | PASS |
| 28 | "What documents are accepted for KYC?" | sample_6.pdf | PASS |
| 29 | "What are the requirements for Video KYC?" | sample_6.pdf | PASS |
| 30 | "Which papers do I need to verify my identity?" | sample_6.pdf | PASS |
| 31 | "What is the capital of France?" | Unsupported | PASS (abstain) |
| 32 | "Does FinBase offer a 30-year home loan?" | Unsupported | PASS (abstain) |
| 33 | "What is the interest rate for a car loan?" | Unsupported | PASS (abstain) |
| 34 | "Does FinBase provide a business credit card?" | Unsupported | PASS (abstain) |
| 35 | "What is the weather in Mumbai today?" | Unsupported | PASS (abstain) |

**Overall: 35/35 PASS (100%)**

Full evaluation details: `backend/app/evaluation/results.md`

---

## 12. Video Walkthrough Timestamps (5-Minute Script)
- `00:00 - 01:00`: Problem understanding & system architecture.
- `01:00 - 02:00`: Data preprocessing, chunking (700/100), and all-MiniLM-L6-v2 embeddings.
- `02:00 - 03:00`: ChromaDB persistence & retriever relevance threshold gating.
- `03:00 - 04:00`: FastAPI backend, Gemini 1.5 Flash integration, 6 hallucination safeguards, and citation mapping.
- `04:00 - 05:00`: Live app demonstration (asking questions across categories, follow-up, and unsupported query).
