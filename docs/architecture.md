# Architecture and request lifecycle

## 1. Active FastAPI + RAG path

The currently wired API path is:

1. A client submits `POST /chat` with a non-empty message and an optional conversation ID.
2. FastAPI validates the message and creates a UUID when no conversation ID is supplied.
3. The process-local dictionary retrieves the last ten stored message entries for that conversation.
4. `rag_service.retrieve_policy_context()` embeds the customer question using `gemini-embedding-001` with 768 output dimensions.
5. The embedding is sent to the local ChromaDB `refund_policy` collection; the query requests the three nearest documents.
6. Retrieved text is inserted into a prompt with recent conversation history and the current question.
7. Gemini `gemini-3.5-flash-lite` generates the customer-facing response.
8. The user and assistant turns are appended to in-memory history and the API returns the conversation ID, reply, and success status.

## 2. Error behavior

- Empty message: HTTP 400.
- Retrieval exception: logged server-side and returned as HTTP 502.
- Generation exception or empty generation: logged server-side and returned as HTTP 502.

The current `/health` route reports that the API process is running; it does not verify Gemini connectivity or ChromaDB readiness.

## 3. Separate support workflow prototype

`support_workflow.py` coordinates intent-specific branches using the conversation dictionary, order-ID extraction, simulated order lookup, and the Gofig knowledge service. It is a separate prototype path, not called from `main.py`'s `/chat` handler.

The order service contains fictional in-memory records. Refund, payment, cancellation, and address-change branches currently return guidance/next-step actions; they do not execute real transactions or query external business systems.

## 4. Knowledge ingestion

The repository contains scripts for website/document loading, FAQ and policy chunking, embedding generation, and ChromaDB indexing. These scripts are preparation utilities, not an automated production ingestion pipeline. The API assumes the required collection has already been populated.

## 5. State and deployment boundaries

- Conversation history is process-local memory. It is lost on restart and not shared across workers.
- ChromaDB is configured as a local persistent directory.
- Gemini is an external managed API dependency.
- No frontend source, deployment manifest, container build, CI workflow, authentication layer, or live CRM integration was present in the supplied archive.

## 6. Architecture diagram

```mermaid
flowchart LR
  subgraph Client
    U[Customer UI / API client]
  end
  subgraph FastAPI["FastAPI process"]
    EP["POST /chat"]
    VAL["Input validation"]
    MEM["In-memory conversation map"]
    PROMPT["Grounded prompt assembly"]
  end
  subgraph Retrieval["RAG retrieval"]
    EMB["Gemini embedding API"]
    VDB[("ChromaDB · refund_policy")]
  end
  subgraph Generation["Answer generation"]
    LLM["Gemini generation API"]
  end
  U --> EP --> VAL --> MEM
  MEM --> EMB --> VDB --> PROMPT --> LLM --> MEM
  MEM --> EP --> U
```
