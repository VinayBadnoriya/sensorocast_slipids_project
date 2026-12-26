# Test Plan — FinBase RAG Chatbot

After all fixes are applied, manually verify the following 4 scenarios:

## Test 1: Grounded Question → Clean Answer, Sources Populated
**Action:** Start backend server, then:
```
curl -X POST http://127.0.0.1:8000/api/chat -H "Content-Type: application/json" -d '{"question":"foreclosure charge personal loan"}'
```
**Expected response:**
```json
{
  "answer": "Clean prose describing the foreclosure charge (3% of outstanding principal), no citation markers in the text.",
  "sources": [
    {"document": "sample_5.pdf", "section": "Section 4.2", "page": 14}
  ],
  "grounded": true
}
```
**Pass criteria:** Answer contains no `[Source: ...]` markers, sources array is populated with document/page info, grounded=true.

## Test 2: Unsupported Question → Abstain Message, Sources Empty
**Action:**
```
curl -X POST http://127.0.0.1:8000/api/chat -H "Content-Type: application/json" -d '{"question":"what is the capital of france?"}'
```
**Expected response:**
```json
{
  "answer": "I couldn't find this information in the FinBase knowledge base. Please contact FinBase customer support for clarification.",
  "sources": [],
  "grounded": false
}
```
**Pass criteria:** Answer is the exact abstain message, sources is empty array [], grounded=false.

## Test 3: LLM Down → Retries Logged, User Sees Generic 503 Error
**Action:** Temporarily set an invalid model name in `.env`:
```
LLM_MODEL=gemini-999-flash
```
Then restart server and send a valid question:
```
curl -X POST http://127.0.0.1:8000/api/chat -H "Content-Type: application/json" -d '{"question":"foreclosure charge personal loan"}'
```
**Expected:** After 3 retry attempts (1s, 2s, 4s backoff), user receives HTTP 503 with generic message:
```json
{"detail": "The assistant is temporarily unavailable. Please try again in a moment."}
```
**Pass criteria:** No raw exception text in response, 503 status code, retries logged in server console.

## Test 4: Follow-up Question → Context Preserved
**Action:**
1. First question: `curl -X POST http://127.0.0.1:8000/api/chat -H "Content-Type: application/json" -d '{"question":"What is the foreclosure charge?"}'`
2. Follow-up (same conversation_id): `curl -X POST http://127.0.0.1:8000/api/chat -H "Content-Type: application/json" -d '{"question":"What about GST?"}'`
**Expected:** Follow-up question is resolved into a standalone query using conversation history, and retrieval uses context from the first question.

---
All tests to be verified manually after backend + frontend startup.