# SupportAI — AI-Powered Customer Support

SupportAI is a Gofig-focused customer-support prototype that combines retrieval-augmented generation (RAG) with a FastAPI chat API and a separate intent-driven support workflow.

It is designed to answer company-policy questions from retrieved knowledge, retain short conversation context during a running process, and demonstrate structured handling for common order-support intents.

> **Project status:** prototype / development. The current implementation uses in-memory conversation state and a simulated order dataset. It is not a production deployment and does not yet connect to a live CRM, order-management system, ticketing platform, or persistent conversation store.

## What it currently does

- Exposes a FastAPI chat endpoint at `POST /chat`.
- Embeds a customer query with Google's Gemini embedding model (`gemini-embedding-001`, 768 dimensions).
- Retrieves up to three matching policy chunks from a persistent ChromaDB collection.
- Sends the retrieved policy context and recent conversation turns to Gemini for a grounded response.
- Returns a conversation ID and assistant reply.
- Includes separate intent classification, order-ID extraction, simulated order lookup, and support-routing modules for common customer-support cases.
- Includes data-preparation scripts for loading, chunking, embedding, and indexing Gofig knowledge.

## System architecture

The diagram below describes the **active API request path** implemented by `backend/main.py` and `backend/rag_service.py`.

```mermaid
flowchart TB
    C[Customer / Client] -->|POST /chat: message + optional conversation_id| API[FastAPI Application]
    API --> V[Validate request]
    V --> S[Resolve conversation ID]
    S --> H[Read recent in-memory history]
    H --> E[Gemini Embedding API\n gemini-embedding-001 · 768 dimensions]
    E --> Q[ChromaDB similarity search\n refund_policy collection · top 3]
    Q --> CTX[Retrieved policy context]
    CTX --> P[Build grounded prompt\n policy + recent history + question]
    P --> G[Gemini Generation API\n gemini-3.5-flash-lite]
    G --> R[Append turns to in-memory history]
    R --> OUT[JSON response\n conversation_id + reply + status]
    OUT --> C
    Q -. retrieval failure .-> ERR[HTTP 502]
    G -. generation failure .-> ERR
    V -. empty message .-> BAD[HTTP 400]
```

## Support workflow modules

The repository also contains a **separate workflow prototype** in `backend/support_workflow.py`. It is not currently invoked by the `/chat` endpoint.

```mermaid
flowchart TD
    M[Customer message] --> I[Intent classifier]
    I --> D{Detected intent}
    D -->|Delivery delay / order status| O[Require order ID]
    D -->|Refund request| RF[Require order ID; return policy-check next step]
    D -->|Damaged product| DP[Collect order ID / damage details; query knowledge]
    D -->|Payment issue| PY[Require order ID; return payment-check next step]
    D -->|Cancellation| CA[Require order ID; return cancellation-check next step]
    D -->|Address change| AD[Require order ID; return dispatch-check next step]
    D -->|General query| RAG[Retrieve Gofig knowledge and generate answer]
    D -->|Other / unresolved| ESC[Human-support escalation response]
    O --> LOOK[Simulated order lookup]
    LOOK --> RES[Return order details or not-found response]
```

The intent classifier, order extractor, conversation manager, and order lookup are currently standalone modules. Several workflow branches return a next-step message rather than performing a live transaction.

## Repository layout

```text
.
├── backend/
│   ├── main.py                    # FastAPI app and /chat endpoint
│   ├── rag_service.py             # Embedding + ChromaDB policy retrieval
│   ├── gofig_knowledge_service.py # Gofig knowledge retrieval and answer generation
│   ├── support_workflow.py        # Intent-driven support routing prototype
│   ├── intent_classifier.py       # Gemini-based intent classification
│   ├── conversation_manager.py    # In-memory workflow conversation state
│   ├── order_extractor.py         # GOF order-ID extraction
│   ├── order_service.py           # Simulated order records
│   ├── documents/                 # PDF reader utilities
│   └── ...                        # Ingestion, chunking, embedding and validation scripts
├── docs/
│   └── architecture.md
├── .env.example
├── .gitignore
└── requirements.txt
```

## Technology

| Area | Technology |
|---|---|
| API | Python, FastAPI, Pydantic |
| LLM / embeddings | Google Gemini via `google-genai` |
| Vector database | ChromaDB |
| Retrieval | Dense vector similarity search (cosine collection configured in Gofig indexing pipeline) |
| Conversation state | In-memory Python dictionary (prototype limitation) |

## Run locally

### 1. Prerequisites

- Python 3.10+
- A Google AI API key with access to the configured Gemini models
- A populated ChromaDB database containing the `refund_policy` collection

### 2. Install dependencies

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r ../requirements.txt
```

### 3. Configure environment

Create `backend/.env`:

```env
GEMINI_API_KEY=your_google_ai_api_key
```

Never commit `.env` or API keys.

### 4. Prepare the vector index

The API expects a local ChromaDB database at `backend/chroma_db` with a collection named `refund_policy`. The repository includes document-processing scripts, but the vector database itself is intentionally not committed. Build or provision the collection before starting the API.

### 5. Start the API

From the `backend` directory:

```bash
uvicorn main:app --reload
```

- API root: `http://127.0.0.1:8000/`
- Health check: `http://127.0.0.1:8000/health`
- Interactive API docs: `http://127.0.0.1:8000/docs`

## API reference

### `POST /chat`

Request:

```json
{
  "message": "What is the refund policy?",
  "conversation_id": null
}
```

Response shape:

```json
{
  "conversation_id": "generated-or-reused-id",
  "reply": "Assistant response based on retrieved policy context.",
  "status": "success"
}
```

The `conversation_id` can be sent again to reuse the in-memory conversation. State is lost when the process restarts and is not shared between multiple workers.

### Other endpoints

- `GET /` — service welcome/status payload.
- `GET /health` — basic process health response. This is not a dependency-readiness check.

## Configuration and operational notes

- The API currently uses fixed model identifiers in source code.
- The API requires a pre-existing ChromaDB collection named `refund_policy`.
- The separate Gofig knowledge service uses a collection named `gofig_support`; keep the two index paths/collection names distinct unless intentionally consolidating them.
- The workflow prototype's order records are hard-coded examples and are not real customer data.
- Do not put real customer information, API keys, vector database files, virtual environments, or generated local datasets in version control.

## Known limitations and next engineering steps

1. Replace in-memory conversation state with a persistent store and define retention/deletion policies.
2. Connect order lookup to an authenticated order-management API; remove simulated records.
3. Add request authentication, rate limiting, input-size limits, and abuse protection before public exposure.
4. Add structured logging, request IDs, metrics, tracing, and dependency-aware readiness checks.
5. Add retrieval evaluation, relevance thresholds, citation/source display, and tests for unsupported questions.
6. Add retry/backoff and timeout policies for external model calls.
7. Add automated tests and CI checks for API, retrieval, and workflow behavior.
8. Integrate the standalone intent/workflow path into the API only after defining a single request orchestration contract.
9. Add a frontend only when its source is available; the uploaded archive contained an empty frontend directory.

## Security

- Store credentials in environment variables or a managed secret store.
- Never expose the Gemini API key in browser code.
- Treat retrieved documents and customer messages as untrusted input.
- Do not log secrets or unnecessary personal/customer data.
- Add authorization and tenant isolation before supporting multiple businesses.

## License

No license has been specified yet. Add a license file before accepting external contributions.
